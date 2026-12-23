import sys, os, base64; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 1469: 배포 파이프라인 단원 157(시크릿 관리) 실습 — 세트 1222 뒤에 둔다. 실습 5개 + 퀴즈 2개(실습 71%).
# 근거: 2026-12-17 "분야는 잘게 쪼개졌는데 아직 분야 내용이 많이 안 채워졌다" 보강. 단원 157 은 110·111(Vault 퀴즈), 1008(Vault 기록 읽기), 1050(git 유출·인증서), 1222(k8s Secret·Vault 흉내).
# 샌드박스 linux-db(etude-linux + MariaDB 10.6, python3, openssl). Vault·age·git-crypt 는 없으므로 리눅스 기본 도구로 비밀을 다룬다.
# 비교한 세트: 1050(유출 커밋·기록 지우기·pre-commit·.env 추적·인증서·키 권한), 1222(Secret 풀어 유출 찾기·감사 로그·KV 버전·계정 두 개 로테이션·남은 동적 계정),
#   1008·110·111(Vault), 1221:5·6(set -x 로 로그에 찍힌 토큰·빌드 로그 가리기), 1220:5(Jenkinsfile 의 레지스트리 비밀번호).
#   새 각도: 환경 변수로 샌 토큰을 아직 들고 있는 프로세스(/proc/PID/environ), 백업 스크립트의 비밀번호를 옵션 파일로(실제 접속 계정을 general_log 로 채점),
#   openssl 로 암호화한 설정 파일을 평문 파일 없이 고치기, 재시작 없이 HUP 으로 토큰 바꾸기(새 값 허용→교체→재로드→옛 값 폐기 순서, 거부 0건),
#   개발팀에 줄 DB 덤프에서 비밀 열 가리기(원본은 그대로).
# 정답 기준값은 /var/tmp/.lab_* (위협 모델: 학습자는 root, 신뢰). 채점은 dash.

def put(path, text):
    return f"echo {base64.b64encode(text.encode()).decode()} | base64 -d > {path}"

CLEAN = r'''umask 022
pkill -f '^python3 /srv/(svc|api|sync)/' 2>/dev/null || true; sleep 0.3
rm -rf /srv/svc /srv/backup /srv/app /srv/api /srv/sync /etc/backup /etc/app /etc/sync /srv/incident.txt /tmp/*.txt /tmp/*.sql /tmp/*.cnf /var/tmp/.lab_*
'''

def setup(body, db=False):
    pre = (DBUP + '; ') if db else ''
    return pre + put('/var/tmp/.s.sh', 'set -e\n' + CLEAN + body) + ' && sh /var/tmp/.s.sh; rc=$?; rm -f /var/tmp/.s.sh; exit $rc'

def hexr(n):
    return f"$(od -An -N{n} -tx1 /dev/urandom | tr -d ' \\n')"

# 1: 서비스 다섯 개. 두 개가 아직 유출된 옛 토큰을 환경 변수로 들고 있다
SVC = r'''mkdir -p /srv/svc
for s in billing mailer search report gateway; do printf 'import time\nwhile True:\n    time.sleep(60)\n' > /srv/svc/$s.py; done
old="tok_live_HEX1"; new="tok_live_HEX2"
printf '사고 기록\n- 유출된 토큰: %s\n- 새 토큰으로 바꿨고 서비스 설정도 고쳤다\n- 남은 일: 옛 토큰을 아직 들고 도는 프로세스 찾아 재시작\n' "$old" > /srv/incident.txt
a=$(( $(od -An -N1 -tu1 /dev/urandom) % 5 )); b=$(( (a + 1 + $(od -An -N1 -tu1 /dev/urandom) % 4) % 5 )); i=0; : > /var/tmp/.lab_leaked
for s in billing mailer search report gateway; do
  if [ $i = $a ] || [ $i = $b ]; then v=$old; echo $s >> /var/tmp/.lab_leaked; else v=$new; fi
  case $s in billing) n=PAY_TOKEN;; mailer) n=MAIL_API_KEY;; search) n=SEARCH_TOKEN;; report) n=API_TOKEN;; *) n=UPSTREAM_AUTH;; esac
  env "$n=$v" LANG=C.UTF-8 setsid python3 /srv/svc/$s.py </dev/null >/dev/null 2>&1 &
  i=$((i+1))
done
sort -o /var/tmp/.lab_leaked /var/tmp/.lab_leaked
sleep 0.5
'''.replace('HEX1', hexr(12)).replace('HEX2', hexr(12))
S1 = setup(SVC)

# 2: 백업 스크립트에 비밀번호가 그대로 있다
BPW = hexr(10)
S2 = setup(r'''pw="bk_''' + BPW + r'''"; echo "$pw" > /var/tmp/.lab_pw
mariadb -e "DROP DATABASE IF EXISTS shop; CREATE DATABASE shop; USE shop; CREATE TABLE orders (id INT PRIMARY KEY, amount INT); INSERT INTO orders VALUES (1,1200),(2,5300),(3,800);
 DROP USER IF EXISTS backup@localhost; CREATE USER backup@localhost IDENTIFIED BY '$pw'; GRANT SELECT, LOCK TABLES, SHOW VIEW, TRIGGER, EVENT ON shop.* TO backup@localhost;"
mkdir -p /srv/backup
printf '#!/bin/sh\n# 매일 03:00 cron 이 root 로 실행한다\nmysqldump -ubackup -p%s --no-tablespaces --single-transaction shop > /srv/backup/shop.sql\n' "$pw" > /srv/backup/backup.sh
chmod 755 /srv/backup/backup.sh
printf '0 3 * * * root /srv/backup/backup.sh\n' > /etc/cron.d/shop-backup
''', db=True)

# 3: openssl 로 암호화한 설정 파일
S3 = setup(r'''mkdir -p /srv/app /etc/app; chmod 700 /etc/app
umask 077; openssl rand -hex 32 > /etc/app/config.key; openssl rand -hex 12 > /etc/app/new_db_password; umask 022
old=$(openssl rand -hex 12); new=$(cat /etc/app/new_db_password); h="10.0.$(( $(od -An -N1 -tu1 /dev/urandom) % 200 + 1 )).$(( $(od -An -N1 -tu1 /dev/urandom) % 200 + 1 ))"
printf 'db_host=%s\ndb_user=app\ndb_password=%s\napi_url=https://api.example.com/v2\ntimeout_sec=5\n' "$h" "$old" | openssl enc -aes-256-cbc -pbkdf2 -salt -pass file:/etc/app/config.key -out /srv/app/config.enc
printf 'db_host=%s\ndb_user=app\ndb_password=%s\napi_url=https://api.example.com/v2\ntimeout_sec=5\n' "$h" "$new" > /var/tmp/.lab_plain
chmod 600 /var/tmp/.lab_plain
printf '#!/bin/sh\n# 앱이 시작할 때 설정을 메모리로만 푼다\nopenssl enc -d -aes-256-cbc -pbkdf2 -pass file:/etc/app/config.key -in /srv/app/config.enc\n' > /srv/app/show-config.sh
chmod 700 /srv/app/show-config.sh
''')

# 4: 토큰을 쓰는 서비스와 그 토큰을 확인하는 API
API_PY = r'''import hashlib, http.server, time
ALLOW = '/srv/api/tokens.allow'
class H(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        tok = (self.headers.get('X-Token') or '').strip()
        try:
            allowed = {l.strip() for l in open(ALLOW) if l.strip()}
        except OSError:
            allowed = set()
        h = hashlib.sha256(tok.encode()).hexdigest()[:12]
        if tok and tok in allowed:
            open('/srv/api/last_ok', 'w').write(h + '\n')
            self.send_response(200); self.end_headers(); self.wfile.write(b'ok\n')
        else:
            with open('/srv/api/fail.log', 'a') as f:
                f.write(time.strftime('%H:%M:%S') + ' 거부 token=' + h + '\n')
            self.send_response(401); self.end_headers()
    def log_message(self, *a):
        pass
http.server.ThreadingHTTPServer(('127.0.0.1', 9100), H).serve_forever()
'''
SYNC_PY = r'''import os, signal, time, urllib.request
F = '/etc/sync/token'
LOG = '/srv/sync/sync.log'
def log(m):
    with open(LOG, 'a') as f:
        f.write(time.strftime('%H:%M:%S') + ' ' + m + '\n')
tok = open(F).read().strip()
want = [False]
signal.signal(signal.SIGHUP, lambda *a: want.__setitem__(0, True))
open('/srv/sync/sync.pid', 'w').write(str(os.getpid()) + '\n')
log('시작')
while True:
    if want[0]:
        want[0] = False
        try:
            tok = open(F).read().strip(); log('토큰 다시 읽음')
        except OSError as e:
            log('토큰 다시 읽기 실패: ' + str(e))
    try:
        urllib.request.urlopen(urllib.request.Request('http://127.0.0.1:9100/', headers={'X-Token': tok}), timeout=2).read()
    except Exception as e:
        log('요청 실패: ' + str(e))
    time.sleep(0.2)
'''
S4 = setup(r'''id syncer >/dev/null 2>&1 || useradd -r -M -s /usr/sbin/nologin syncer
mkdir -p /srv/api /srv/sync /etc/sync
''' + put('/srv/api/server.py', API_PY) + '\n' + put('/srv/sync/sync.py', SYNC_PY) + r'''
chown syncer:syncer /srv/sync; chown root:syncer /etc/sync; chmod 750 /etc/sync
old=$(openssl rand -hex 16); echo "$old" > /var/tmp/.lab_old
echo "$old" > /srv/api/tokens.allow; : > /srv/api/fail.log
umask 027; echo "$old" > /etc/sync/token; umask 022; chown root:syncer /etc/sync/token; chmod 640 /etc/sync/token
setsid python3 /srv/api/server.py </dev/null >/dev/null 2>&1 &
for i in $(seq 1 50); do (exec 3<>/dev/tcp/127.0.0.1/9100) 2>/dev/null && break; python3 -c "import socket; socket.create_connection(('127.0.0.1', 9100), 0.2)" 2>/dev/null && break; sleep 0.1; done
setsid setpriv --reuid=syncer --regid=syncer --init-groups python3 /srv/sync/sync.py </dev/null >/dev/null 2>&1 &
want=$(printf %s "$old" | sha256sum | cut -c1-12)
for i in $(seq 1 50); do [ "$(cat /srv/api/last_ok 2>/dev/null)" = "$want" ] && [ -s /srv/sync/sync.pid ] && break; sleep 0.1; done
cp /srv/sync/sync.pid /var/tmp/.lab_pid; : > /srv/api/fail.log
''')

# 5: 개발팀에 줄 덤프
S5 = setup(r'''mariadb -e "DROP DATABASE IF EXISTS crm; DROP DATABASE IF EXISTS crm_chk; CREATE DATABASE crm; USE crm;
 CREATE TABLE customers (id INT PRIMARY KEY, name VARCHAR(30), email VARCHAR(60), plan VARCHAR(10), api_key VARCHAR(60), password_hash VARCHAR(100));
 CREATE TABLE orders (id INT PRIMARY KEY, customer_id INT, amount INT);"
n=$(( $(od -An -N1 -tu1 /dev/urandom) % 8 + 12 ))
for i in $(seq 1 $n); do
  k="ak_live_$(openssl rand -hex 12)"; h="\$2b\$10\$$(openssl rand -hex 26)"; p=$(case $((i % 3)) in 0) echo free;; 1) echo pro;; *) echo team;; esac)
  echo "INSERT INTO customers VALUES ($i,'user$i','user$i@example.com','$p','$k','$h'); INSERT INTO orders VALUES ($i,$i,$(( i * 1300 )));"
done | mariadb crm
mariadb -N crm -e "SELECT api_key FROM customers UNION ALL SELECT password_hash FROM customers" > /var/tmp/.lab_secrets
mariadb -N crm -e "SELECT COUNT(*), SUM(CRC32(CONCAT_WS('|',id,name,email,plan,api_key,password_hash))) FROM customers" > /var/tmp/.lab_orig
''', db=True)

b = SetBuilder(1469, '서버에서 비밀 지키기: 환경 변수로 샌 토큰, 백업 비밀번호를 옵션 파일로, 암호화한 설정 고치기, 재시작 없는 토큰 교체, 덤프의 비밀 열 가리기',
               'Vault 같은 도구가 없는 서버에서도 비밀은 매일 다룹니다. 유출된 토큰을 아직 환경 변수로 들고 있는 프로세스를 /proc 에서 찾고, 백업 스크립트의 DB 비밀번호를 옵션 파일로 옮기고, '
               'openssl 로 암호화한 설정 파일을 평문 파일 없이 고치고, 요청이 한 번도 거부되지 않게 재시작 없이 토큰을 바꾸고, 개발팀에 줄 DB 덤프에서 비밀 열을 가립니다.',
               'linux-db', '배포 파이프라인', 157, 0, '🔐',
               [{"title": "proc(5): /proc/PID/environ·cmdline", "url": "https://man7.org/linux/man-pages/man5/proc.5.html"},
                {"title": "MariaDB 옵션 파일(--defaults-extra-file)", "url": "https://mariadb.com/kb/en/configuring-mariadb-with-option-files/"},
                {"title": "openssl enc", "url": "https://docs.openssl.org/3.0/man1/openssl-enc/"},
                {"title": "OWASP Secrets Management Cheat Sheet", "url": "https://cheatsheetseries.owasp.org/cheatsheets/Secrets_Management_Cheat_Sheet.html"}], 1469)
b.use_case = '토큰이 샜을 때 아직 옛 값을 쓰는 프로세스를 찾거나, 스크립트·설정·덤프에 박힌 비밀번호를 치우거나, 서비스를 멈추지 않고 비밀을 바꿀 때 그대로 써요.'

# 1
b.nt('유출된 토큰을 아직 환경 변수로 들고 있는 서비스 찾기',
     '`/srv/incident.txt` 에 유출된 토큰과 그 뒤 조치가 적혀 있습니다. 설정은 새 토큰으로 고쳤지만, 환경 변수는 **프로세스가 시작할 때** 정해지므로 재시작하지 않은 서비스는 옛 토큰을 계속 씁니다.\n\n'
     '`/srv/svc/*.py` 로 도는 서비스 중 아직 유출된 토큰을 환경 변수로 들고 있는 것의 이름(예: `billing`)을 한 줄에 하나씩 정렬해 `/tmp/leaked.txt` 에 쓰세요. 서비스마다 변수 이름이 다릅니다.',
     '프로세스의 환경 변수는 `/proc/<PID>/environ` 에 NUL 문자로 구분돼 있습니다(`tr \'\\0\' \'\\n\' < /proc/PID/environ`). 변수 이름이 아니라 **값**으로 찾고, 어느 서비스인지는 `/proc/<PID>/cmdline` 으로 봅니다.',
     "old=$(awk '/유출된 토큰/ {print $NF}' /srv/incident.txt)\n"
     "for p in $(pgrep -f '^python3 /srv/svc/'); do\n  tr '\\0' '\\n' < /proc/$p/environ | grep -qF \"$old\" && basename $(tr '\\0' '\\n' < /proc/$p/cmdline | sed -n 2p) .py\ndone | sort > /tmp/leaked.txt\ncat /tmp/leaked.txt\n\n"
     "# environ 은 그 프로세스 주인과 root 만 읽는다. 하지만 자식 프로세스에 그대로 물려주고, 오류 보고·코어 덤프·디버그 화면(env 출력)으로 새기 쉽다\n"
     "# 설정 파일만 고치고 끝내면 안 된다. 비밀을 바꾼 뒤에는 그 값을 들고 있는 프로세스를 찾아 재시작해야 끝난다",
     S1,
     [chk('/tmp/leaked.txt 에 서비스 이름을 썼다', 'grep -qxE "[a-z]+" /tmp/leaked.txt'),
      chk('옛 토큰을 든 서비스를 모두, 그것만 적었다', '[ -s /var/tmp/.lab_leaked ] && [ "$(grep . /tmp/leaked.txt | tr -d " \\t" | sort)" = "$(cat /var/tmp/.lab_leaked)" ]')])

# 2
b.nt('백업 스크립트의 DB 비밀번호를 옵션 파일로 옮기기',
     '`/srv/backup/backup.sh` 는 cron 이 매일 돌리는 백업 스크립트인데, `backup` 계정 비밀번호가 명령줄에 그대로 적혀 있고 파일은 누구나 읽을 수 있습니다(755).\n\n'
     '- 비밀번호를 MariaDB 옵션 파일 `/etc/backup/my.cnf` 로 옮기세요. 이 파일은 **root 만** 읽고 쓸 수 있어야 합니다.\n'
     '- `backup.sh` 에는 비밀번호가 없어야 하고, 여전히 **`backup` 계정으로** 접속해 `/srv/backup/shop.sql` 을 만들어야 합니다.',
     '옵션 파일은 `[client]` 묶음 아래 `user=` 와 `password=` 를 적습니다. 스크립트에서는 `mysqldump --defaults-extra-file=파일 ...` 로 읽게 하는데, 이 옵션은 **맨 앞**에 와야 합니다. '
     '파일은 `umask 077` 을 먼저 하고 만들거나 `install -m 600` 으로 만들면 처음부터 남이 못 읽습니다.',
     "pw=$(sed -n 's/.*-p\\([^ ]*\\).*/\\1/p' /srv/backup/backup.sh)\nmkdir -p /etc/backup\n"
     "(umask 077; printf '[client]\\nuser=backup\\npassword=%s\\n' \"$pw\" > /etc/backup/my.cnf)\n"
     "sed -i 's#^mysqldump .*#mysqldump --defaults-extra-file=/etc/backup/my.cnf --no-tablespaces --single-transaction shop > /srv/backup/shop.sql#' /srv/backup/backup.sh\n"
     "ls -l /etc/backup/my.cnf\n/srv/backup/backup.sh && head -5 /srv/backup/shop.sql\n\n"
     "# -p값 은 스크립트 파일·셸 기록에 남고, 실행되는 동안 ps 에도 잠깐 보인다(mysqldump 가 곧 xxx 로 덮지만 그 전에 읽힐 수 있다)\n"
     "# root 의 unix_socket 접속으로 바꾸면 비밀번호는 없어지지만 백업이 SELECT 만 가진 계정이 아니라 root 권한으로 돈다",
     S2,
     [chk('스크립트에 비밀번호가 없다', '[ -s /var/tmp/.lab_pw ] && [ -f /srv/backup/backup.sh ] && ! grep -qF "$(cat /var/tmp/.lab_pw)" /srv/backup/backup.sh'),
      chk('옵션 파일은 root 만 읽고 쓸 수 있다', 'f=/etc/backup/my.cnf; [ -f $f ] && [ "$(stat -c %U $f)" = root ] && case "$(stat -c %a $f)" in 600|400) true;; *) false;; esac'),
      chk('옵션 파일만으로 backup 계정에 접속된다',
          '[ -s /var/tmp/.lab_pw ] && grep -qF "$(cat /var/tmp/.lab_pw)" /etc/backup/my.cnf && '
          '[ "$(timeout 10 mariadb --defaults-extra-file=/etc/backup/my.cnf -N -e "SELECT CURRENT_USER()" 2>/dev/null)" = "backup@localhost" ]'),
      chk('스크립트가 그 옵션 파일로 비밀번호를 읽는다',
          'grep -qE "mysqldump[[:space:]]+--defaults-(extra-)?file=/etc/backup/my.cnf" /srv/backup/backup.sh && ! grep -qE "(^|[[:space:]])(-p|--password)" /srv/backup/backup.sh'),
      chk('스크립트가 backup 계정으로 접속해 덤프를 만든다',
          'rm -f /srv/backup/shop.sql; mariadb -e "SET GLOBAL log_output=\'TABLE\'; TRUNCATE mysql.general_log; SET GLOBAL general_log=1" && '
          '{ timeout 20 sh /srv/backup/backup.sh >/dev/null 2>&1; r=$?; mariadb -e "SET GLOBAL general_log=0"; [ $r = 0 ]; } && '
          '[ "$(mariadb -N -e "SELECT COUNT(*) FROM mysql.general_log WHERE command_type=\'Connect\' AND argument LIKE \'backup@localhost%\'")" -ge 1 ] && '
          'grep -q "CREATE TABLE .orders." /srv/backup/shop.sql && grep -q "INSERT INTO .orders." /srv/backup/shop.sql')])

# 3
b.nt('암호화한 설정 파일의 비밀번호를 평문 파일 없이 바꾸기',
     '앱 설정 `/srv/app/config.enc` 는 openssl 로 암호화돼 있고, 앱은 `/srv/app/show-config.sh` 처럼 키 파일 `/etc/app/config.key` 로 풀어 메모리에서만 읽습니다.\n\n'
     'DB 비밀번호가 바뀌었습니다. 새 값은 `/etc/app/new_db_password` 에 있습니다. `config.enc` 안의 `db_password` 줄만 새 값으로 바꾸세요. 다른 줄은 그대로, 앱이 쓰는 같은 키·같은 방식으로 풀려야 합니다. '
     '작업 중에도 `/srv/app` 이나 `/tmp` 에 평문 설정 파일을 남기지 마세요.',
     '`openssl enc -d ... -in config.enc` 의 출력을 파이프로 `sed` 에 넘기고, 다시 `openssl enc ... -out 새파일` 로 암호화한 뒤 `mv` 로 바꿉니다. 암호화 옵션은 `show-config.sh` 의 풀기 명령에서 `-d` 만 뺀 것입니다. '
     '`-out` 과 `-in` 을 같은 파일로 주면 읽기 전에 비워집니다.',
     "K=/etc/app/config.key; new=$(cat /etc/app/new_db_password)\ncd /srv/app\n"
     "openssl enc -d -aes-256-cbc -pbkdf2 -pass file:$K -in config.enc \\\n  | sed \"s/^db_password=.*/db_password=$new/\" \\\n"
     "  | openssl enc -aes-256-cbc -pbkdf2 -salt -pass file:$K -out config.enc.new && mv config.enc.new config.enc\n"
     "./show-config.sh\n\n"
     "# 풀어서 파일로 쓰고 고친 뒤 지우면, 지운 파일도 디스크·백업·편집기 임시 파일에 남을 수 있다. 파이프로 이어 평문이 디스크에 닿지 않게 한다\n"
     "# -pbkdf2 를 빼거나 다른 암호 방식을 쓰면 앱의 풀기 명령이 실패한다. 키 파일은 root 만 읽게 따로 둔다",
     S3,
     [chk('앱 방식으로 풀면 비밀번호만 새 값이다',
          '[ -s /var/tmp/.lab_plain ] && [ "$(openssl enc -d -aes-256-cbc -pbkdf2 -pass file:/etc/app/config.key -in /srv/app/config.enc 2>/dev/null)" = "$(cat /var/tmp/.lab_plain)" ]'),
      chk('/srv/app 과 /tmp 에 평문 설정이 남지 않았다', '! grep -rlsI "db_password=" /srv/app /tmp >/dev/null')])

# 4
b.nt('요청을 한 번도 거부당하지 않게 재시작 없이 토큰 바꾸기',
     '`sync` 서비스(사용자 `syncer` 로 실행, PID 는 `/srv/sync/sync.pid`)는 `/etc/sync/token` 의 토큰으로 0.2초마다 API(`127.0.0.1:9100`)를 부릅니다. API 는 `/srv/api/tokens.allow` 에 있는 토큰만 받고, 거부한 요청은 `/srv/api/fail.log` 에 남깁니다. '
     '`sync` 는 **HUP 신호**를 받으면 토큰 파일을 다시 읽습니다.\n\n'
     '토큰을 새 값(`openssl rand -hex 16`)으로 바꾸세요. 조건은 이렇습니다.\n\n'
     '- `sync` 를 재시작하지 않는다(같은 PID).\n- 바꾸는 동안 거부된 요청이 **한 건도** 없어야 한다.\n- 끝나면 허용 목록에는 새 토큰만 남는다.\n'
     '- 토큰 파일의 소유자·권한은 지금과 같게(`root:syncer`, 640) 둔다.',
     '순서가 중요합니다. 새 값을 받을 쪽(API)이 먼저 알고 있어야 하고, 옛 값은 서비스가 새 값으로 바꾼 것을 확인한 뒤에 뺍니다. `/srv/sync/sync.log` 에 다시 읽었는지가 찍힙니다. '
     '새 파일을 만들어 `mv` 하면 권한이 바뀔 수 있으니 `install -m 640 -o root -g syncer` 나 기존 파일에 덮어쓰기를 씁니다.',
     "old=$(cat /etc/sync/token); new=$(openssl rand -hex 16)\n"
     "echo \"$new\" >> /srv/api/tokens.allow                  # 1. 받는 쪽이 새 값을 먼저 안다\n"
     "printf '%s\\n' \"$new\" > /tmp/t && install -m 640 -o root -g syncer /tmp/t /etc/sync/token && rm -f /tmp/t   # 2. 권한 그대로 교체\n"
     "kill -HUP $(cat /srv/sync/sync.pid)                      # 3. 재시작 없이 다시 읽게\n"
     "sleep 1; tail -2 /srv/sync/sync.log; cat /srv/api/last_ok; printf %s \"$new\" | sha256sum | cut -c1-12   # 4. 새 값으로 성공하는지 확인\n"
     "sed -i \"/^$old\\$/d\" /srv/api/tokens.allow             # 5. 그다음에야 옛 값을 폐기\n"
     "cat /srv/api/tokens.allow; cat /srv/api/fail.log\n\n"
     "# 옛 값을 먼저 빼면 서비스가 다시 읽기 전 요청이 모두 거부된다. 새 값을 허용 목록보다 먼저 쓰면 다시 읽는 순간부터 거부된다\n"
     "# 파일 권한이 600 root 로 바뀌면 syncer 가 못 읽어 다시 읽기가 실패하고 옛 값을 계속 쓴다(로그에 남는다)",
     S4,
     [chk('토큰 파일이 새 값이고 소유자·권한이 그대로다',
          'f=/etc/sync/token; [ "$(stat -c "%U:%G %a" $f)" = "root:syncer 640" ] && grep -qxE "[0-9a-f]{32}" $f && [ "$(grep -c . $f)" = 1 ] && [ "$(cat $f)" != "$(cat /var/tmp/.lab_old)" ]'),
      chk('허용 목록에는 새 토큰만 있다', '[ "$(grep . /srv/api/tokens.allow | tr -d " \\t")" = "$(cat /etc/sync/token)" ]'),
      chk('같은 프로세스가 새 토큰으로 요청한다',
          'p=$(cat /var/tmp/.lab_pid); [ -n "$p" ] && tr "\\0" " " < /proc/$p/cmdline 2>/dev/null | grep -q "/srv/sync/sync.py" && w=$(printf %s "$(cat /etc/sync/token)" | sha256sum | cut -c1-12) && '
          'i=0; while [ $i -lt 30 ]; do [ "$(cat /srv/api/last_ok 2>/dev/null)" = "$w" ] && [ -n "$(find /srv/api/last_ok -newermt "-2 seconds")" ] && exit 0; sleep 0.1; i=$((i+1)); done; exit 1'),
      chk('바꾸는 동안 거부된 요청이 없다', '[ -f /srv/api/fail.log ] && [ ! -s /srv/api/fail.log ]')])

# 5
b.nt('개발팀에 줄 DB 덤프에서 비밀 열 가리기',
     '개발팀이 버그를 재현하려고 `crm` 데이터베이스 덤프를 달라고 합니다. `customers` 의 `api_key` 와 `password_hash` 는 운영 비밀이라 그대로 줄 수 없습니다.\n\n'
     '`/tmp/crm_masked.sql` 을 만드세요.\n\n- `customers`·`orders` 두 테이블의 모든 행이 들어 있고, `api_key`·`password_hash` 는 모두 `REDACTED` 다. 다른 열은 그대로다.\n'
     '- 진짜 키·해시 값은 파일 어디에도 없다.\n- `mariadb 새DB < /tmp/crm_masked.sql` 로 다른 데이터베이스에 넣을 수 있게, `USE`·`CREATE DATABASE` 문이 없다(`--databases` 없이).\n'
     '- 운영 `crm` 데이터는 **바뀌면 안 된다**.',
     '운영 DB 에서 바로 UPDATE 하면 안 됩니다. `mysqldump crm | mariadb 임시DB` 로 복사본을 만들어 거기서 UPDATE 한 뒤 덤프하고, 임시 DB 는 지웁니다. 덤프 파일을 sed 로 고치는 방법은 값 모양이 제각각이라 빠뜨리기 쉽습니다.',
     "mariadb -e 'CREATE DATABASE crm_mask'\nmysqldump crm | mariadb crm_mask\n"
     "mariadb crm_mask -e \"UPDATE customers SET api_key='REDACTED', password_hash='REDACTED'\"\n"
     "mysqldump crm_mask > /tmp/crm_masked.sql\nmariadb -e 'DROP DATABASE crm_mask'\n"
     "grep -c ak_live_ /tmp/crm_masked.sql      # 0 이어야 한다\n\n"
     "# 운영 데이터를 개발·테스트로 넘길 때는 비밀(키·해시·토큰)과 개인 정보를 가린 사본만 준다. 해시도 비밀이다(오프라인 대입 공격)\n"
     "# 덤프 대상 이름을 바꾸면 덤프 안의 이름도 바뀌지만, --databases 를 쓰지 않으면 USE 문이 없어 어느 DB 에든 넣을 수 있다",
     S5,
     [chk('덤프 파일이 있고 USE·CREATE DATABASE·클라이언트 명령이 없다',
          r"f=/tmp/crm_masked.sql; [ -s $f ] && ! grep -qiE '^[[:space:]]*(USE[[:space:]]|CREATE DATABASE|system[[:space:]]|source[[:space:]]|\\[!.s])' $f"),
      chk('진짜 키·해시 값이 파일에 없다', '[ -s /var/tmp/.lab_secrets ] && [ -s /tmp/crm_masked.sql ] && ! grep -qFf /var/tmp/.lab_secrets /tmp/crm_masked.sql'),
      chk('다른 DB 에 넣으면 행은 그대로이고 비밀 열만 가려진다',
          'pw=$(od -An -N8 -tx1 /dev/urandom | tr -d " \\n"); mariadb -e "DROP DATABASE IF EXISTS crm_chk; CREATE DATABASE crm_chk; DROP USER IF EXISTS chk@localhost; CREATE USER chk@localhost IDENTIFIED BY \'$pw\'; GRANT ALL ON crm_chk.* TO chk@localhost" && '
          '{ setpriv --reuid=nobody --regid=nogroup --clear-groups timeout 20 mariadb -uchk -p$pw crm_chk < /tmp/crm_masked.sql >/dev/null 2>&1; r=$?; mariadb -e "DROP USER IF EXISTS chk@localhost"; [ $r = 0 ]; } && '
          'q() { mariadb -N -e "SELECT COUNT(*), SUM(CRC32(CONCAT_WS(\'|\',id,name,email,plan))) FROM $1.customers UNION ALL SELECT COUNT(*), SUM(CRC32(CONCAT_WS(\'|\',id,customer_id,amount))) FROM $1.orders"; } && '
          '[ "$(q crm_chk)" = "$(q crm)" ] && [ "$(mariadb -N -e "SELECT COUNT(*) FROM crm_chk.customers WHERE api_key<>\'REDACTED\' OR password_hash<>\'REDACTED\' OR api_key IS NULL OR password_hash IS NULL")" = 0 ]; r=$?; mariadb -e "DROP DATABASE IF EXISTS crm_chk"; exit $r'),
      chk('운영 crm 데이터는 그대로다',
          '[ -s /var/tmp/.lab_orig ] && [ "$(mariadb -N crm -e "SELECT COUNT(*), SUM(CRC32(CONCAT_WS(\'|\',id,name,email,plan,api_key,password_hash))) FROM customers")" = "$(cat /var/tmp/.lab_orig)" ]')])

b.choice('다른 사용자가 바로 읽을 수 있는 비밀',
         '앱에 DB 비밀번호를 넘기는 방법 네 가지입니다. 같은 서버에 로그인한 **다른 일반 사용자**가 `ps` 나 `/proc` 만으로 바로 읽을 수 있는 것은?',
         '`/proc/PID/` 아래 파일마다 읽을 수 있는 사람이 다릅니다.',
         ['명령줄 인자 `--password=값` 으로 넘긴다',
          '환경 변수 `DB_PASSWORD=값` 으로 넘긴다',
          '앱 계정만 읽는 600 파일에서 읽는다',
          '표준 입력으로 한 번 넘겨 메모리에 둔다'], 0,
         '`/proc/PID/cmdline` 은 누구나 읽을 수 있어 `ps -ef` 에 명령줄 인자가 그대로 보입니다. `/proc/PID/environ` 은 그 프로세스의 주인과 root 만 읽습니다. 그래도 환경 변수는 자식 프로세스에 물려지고 오류 보고·덤프로 새기 쉬우니, 권한을 좁힌 파일이나 표준 입력이 더 안전합니다.')

b.fill('처음부터 남이 못 읽는 비밀 파일 만들기',
       '새 토큰을 파일로 만들려 합니다. 만든 뒤 `chmod` 하면 그 사이 잠깐 다른 사용자가 읽을 수 있습니다. 파일이 **만들어질 때부터** 주인만 읽고 쓰게 하려면 빈칸에 무엇을 넣을까요?',
       'umask 는 새 파일에서 **빼는** 권한입니다.',
       '( umask {0}; openssl rand -hex 16 > /etc/app/token )',
       ['077', '022', '600', '700'], [0],
       'umask 077 은 그룹·다른 사용자 권한을 모두 빼서 새 파일이 600(디렉터리는 700)으로 만들어집니다. 022 는 기본값이라 644 가 되고, 600·700 은 주인 권한을 빼서 주인도 못 읽는 파일이 됩니다. 괄호(서브셸)로 감싸 이 명령에만 적용합니다.')

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    1: EX + '''cat /srv/incident.txt

# /proc/<PID>/environ 이 그 프로세스가 시작할 때 받은 환경 변수다. 옛 토큰이 든 것을 찾는다
grep -l tok_live_8243230911c5478767ece163 /proc/[0-9]*/environ

# 나온 PID 가 어느 서비스인지 본다
ps -fp 29 32

cat > /tmp/leaked.txt <<'EOF'
billing
report
EOF

# environ 은 그 프로세스 주인과 root 만 읽는다. 하지만 자식 프로세스에 그대로 물려주고, 오류 보고·코어 덤프·디버그 화면(env 출력)으로 새기 쉽다
# 설정 파일만 고치고 끝내면 안 된다. 비밀을 바꾼 뒤에는 그 값을 들고 있는 프로세스를 찾아 재시작해야 끝난다''',
    2: EX + '''cat /srv/backup/backup.sh

# 주인만 읽고 쓰는(600) 빈 파일을 먼저 만들고, 거기에 비밀번호를 옮긴다
mkdir -p /etc/backup
install -m 600 /dev/null /etc/backup/my.cnf
cat > /etc/backup/my.cnf <<'EOF'
[client]
user=backup
password=bk_58ebacb8d0d0c97e1d80
EOF
ls -l /etc/backup/my.cnf

# --defaults-extra-file 은 맨 앞에 적어야 한다. 사용자와 비밀번호는 그 파일에서 읽는다
```edit /srv/backup/backup.sh
-mysqldump -ubackup -pbk_58ebacb8d0d0c97e1d80 --no-tablespaces --single-transaction shop > /srv/backup/shop.sql
+mysqldump --defaults-extra-file=/etc/backup/my.cnf --no-tablespaces --single-transaction shop > /srv/backup/shop.sql
```

sh /srv/backup/backup.sh; head -n 5 /srv/backup/shop.sql

# -p값 은 스크립트 파일·셸 기록에 남고, 실행되는 동안 ps 에도 잠깐 보인다(mysqldump 가 곧 xxx 로 덮지만 그 전에 읽힐 수 있다)
# root 의 unix_socket 접속으로 바꾸면 비밀번호는 없어지지만 백업이 SELECT 만 가진 계정이 아니라 root 권한으로 돈다''',
    4: '''old=$(cat /etc/sync/token)
new=$(openssl rand -hex 16)

# 1. 받는 쪽이 새 값을 먼저 알게 한다
echo "$new" >> /srv/api/tokens.allow

# 2. 토큰 파일을 바꾼다. 있는 파일에 덮어쓰면 소유자와 권한은 그대로다
echo "$new" > /etc/sync/token
ls -l /etc/sync/token

# 3. HUP 신호로 다시 읽게 하고 로그를 본다
kill -HUP $(cat /srv/sync/sync.pid)
sleep 1; tail -n 2 /srv/sync/sync.log

# 4. 그다음에야 옛 값을 뺀다
sed -i "/$old/d" /srv/api/tokens.allow
sleep 1; cat /srv/api/tokens.allow; cat /srv/api/fail.log

# 옛 값을 먼저 빼면 서비스가 다시 읽기 전 요청이 모두 거부된다. 새 값을 허용 목록보다 먼저 쓰면 다시 읽는 순간부터 거부된다
# 파일 권한이 600 root 로 바뀌면 syncer 가 못 읽어 다시 읽기가 실패하고 옛 값을 계속 쓴다(로그에 남는다)''',
})

if __name__ == '__main__':
    preview(b)
