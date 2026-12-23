import sys, os, base64; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 1472: 로드밸런서 단원 141(HAProxy 운영) 실습 — 1225 뒤에 둔다. 실습 5개 + 객관식 1 + 빈칸 1.
# 근거: 2026-12-17 조정자 배정(로드밸런서 분야 보강, HAProxy TCP(L4) 모드 운영 손연습). 분야의 HAProxy 실습은 거의 모두 mode http 이고,
#   TCP 는 72:3·4(포트 포워딩), 1025:5(stick on src 로 같은 서버), 1002(네트워크 분야, L4 기초) 뿐이라 DB·Redis 앞에 두는 운영 손연습이 없다.
# 샌드박스 linux-db(etude-linux-db: haproxy 2.4.30, MariaDB 10.6, redis 6.0, python3 3.10, nc(openbsd), socat). 진짜 MariaDB(3307)·Redis(6381·6382)·HAProxy 를 띄운다.
#   멈춘 DB 흉내(포트만 열고 아무 말도 안 함)와 "다른 PC 에서 오는 연결" 흉내(출발 주소를 127.0.0.x 로 바꿔 이어 주는 중계)는 python3 표준 라이브러리로 이 파일 안에 둔다.
#   MariaDB 는 skip-name-resolve 로 띄워 계정 호스트를 IP 로만 맞춘다. 학습자는 root. 채점은 dash.
# 비교한 세트(로드밸런서 17세트 51·1450·63·72·84·1023·1025·1225·1227·766·1460·1461·70·92·98·1226·1451 의 문제 목록 + 다른 분야의 같은 도구를 grep):
#   72:2(퀴즈: defaults http 일 때 TCP 주의) 72:3·4(Kafka TCP 포워딩), 1025:5(TCP 에서 stick on src 로 같은 서버), 84:10(http 요청 빈도 429),
#   1226:6·1451:1(로그 종료 상태 — 그래서 여기 객관식은 종료 상태가 아니다), 1111:1(시스템 설계: 비밀번호 없는 Redis 에 role:master tcp-check),
#   1364:4·1652:4·920:7(WebSocket 의 timeout tunnel, http 모드), 1117(tcp 모드 timeout 1h·leastconn).
# 새 각도: 1) defaults http 아래 MariaDB 프런트를 tcp 로 + mysql-check 로 "포트만 열린 멈춘 DB" 빼기(웹은 http 그대로),
#   2) 비밀번호 걸린 Redis 에 점검 전용 ACL 계정으로 AUTH 하고 주인만(앱 비밀번호를 바꿔도 점검은 그대로 — 1111:1 은 AUTH 없음),
#   3) DB 커넥션 풀의 쉬는 연결이 tcp 모드에서 끊김: client 만 올리면 안 되고 tunnel(또는 둘 다), 4) stick-table conn_cur 로 출발 주소마다 동시 연결 3개,
#   5) PROXY protocol 로 MariaDB 가 원래 주소를 보게(send-proxy + proxy_protocol_networks, 계정 호스트 제한 유지).
#   퀴즈: send-proxy 만 켰을 때 MariaDB 쪽 증상(객관식), conn_rate 로 연결 빈도 제한(빈칸, 4번의 conn_cur 와 다른 값).


def put(path, text):
    return f"echo {base64.b64encode(text.encode()).decode()} | base64 -d > {path}"


C = "/srv/haproxy/haproxy.cfg"
SOCK = "/run/haproxy.sock"

HANG_PY = r'''# 멈춘 DB 흉내: python3 hang.py 포트. 연결은 받지만 아무 말도 하지 않는다(프로세스가 멈춘 DB 와 같다)
import socket, sys
l = socket.socket(); l.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
l.bind(('127.0.0.1', int(sys.argv[1]))); l.listen(256)
held = []
while True:
    c, _ = l.accept(); held.append(c); held = held[-200:]
'''

PC_PY = r'''# 다른 PC 흉내: python3 pc.py 출발주소 듣는포트 [목적포트]. 127.0.0.1:듣는포트 로 온 연결을 출발주소에서 127.0.0.1:목적포트(기본 3306)로 이어 준다
import socket, sys, threading
src, lport = sys.argv[1], int(sys.argv[2]); dport = int(sys.argv[3]) if len(sys.argv) > 3 else 3306
def pipe(a, b):
    try:
        while True:
            d = a.recv(65536)
            if not d: break
            b.sendall(d)
    except OSError: pass
    for s in (a, b):
        try: s.shutdown(socket.SHUT_RDWR)
        except OSError: pass
def serve(c):
    try: u = socket.create_connection(('127.0.0.1', dport), timeout=5, source_address=(src, 0))
    except OSError: c.close(); return
    u.settimeout(None)
    threading.Thread(target=pipe, args=(c, u), daemon=True).start(); pipe(u, c)
l = socket.socket(); l.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1); l.bind(('127.0.0.1', lport)); l.listen(64)
while True:
    c, _ = l.accept(); threading.Thread(target=serve, args=(c,), daemon=True).start()
'''

LABCNF = "[mysqld]\nport = 3307\nbind-address = 127.0.0.1\nskip-name-resolve\n"

COMMON = r'''umask 022
pkill -x haproxy 2>/dev/null; pkill -x redis-server 2>/dev/null; pkill -f '^python3 /srv/lab/' 2>/dev/null; sleep 0.3
rm -rf /srv/haproxy /srv/lab /var/tmp/.lab*; mkdir -p /srv/haproxy /srv/lab
waitport() { i=0; while ! nc -z 127.0.0.1 $1 2>/dev/null && [ $i -lt 50 ]; do sleep 0.1; i=$((i+1)); done; }
py() { (setsid python3 /srv/lab/$1 $2 $3 </dev/null >/dev/null 2>&1 &); }
'''

# MariaDB 는 이미 3307 로 떠 있으면 그대로 쓰고(문제마다 setup 이 다시 돈다), 아니면 띄운다. PROXY 설정과 계정은 매번 처음 상태로 되돌린다
DBUP = (put('/etc/mysql/mariadb.conf.d/99-lab.cnf', LABCNF) + "\nchmod 644 /etc/mysql/mariadb.conf.d/99-lab.cnf\n"
        r'''if [ "$(mariadb -N -e 'select @@port' 2>/dev/null)" != 3307 ] || [ "$(mariadb -N -e 'select @@skip_name_resolve' 2>/dev/null)" != 1 ]; then
  mariadb-admin shutdown >/dev/null 2>&1; i=0; while pgrep -x mariadbd >/dev/null && [ $i -lt 50 ]; do sleep 0.2; i=$((i+1)); done
  (nohup mysqld_safe </dev/null >/dev/null 2>&1 &)
  i=0; while ! mariadb -e 'select 1' >/dev/null 2>&1 && [ $i -lt 60 ]; do sleep 0.5; i=$((i+1)); done
fi
mariadb -e "SET GLOBAL proxy_protocol_networks=''; DROP USER IF EXISTS app@'127.0.0.1', report@'127.0.0.5', report@'127.0.0.1', report@'%', report@'127.0.0.6', report@'localhost';
CREATE DATABASE IF NOT EXISTS shop; CREATE TABLE IF NOT EXISTS shop.orders (id INT PRIMARY KEY, amount INT); INSERT IGNORE INTO shop.orders VALUES (1, 1200), (2, 3400);
CREATE USER app@'127.0.0.1' IDENTIFIED BY 'app'; GRANT SELECT ON shop.* TO app@'127.0.0.1';
CREATE USER report@'127.0.0.5' IDENTIFIED BY 'rp'; GRANT SELECT ON shop.* TO report@'127.0.0.5'; GRANT PROCESS ON *.* TO report@'127.0.0.5';"
''')

REDISUP = r'''for p in 6381 6382; do redis-server --port $p --bind 127.0.0.1 --requirepass appPw --masterauth appPw --save '' --appendonly no --daemonize yes >/dev/null; done
waitport 6381; waitport 6382
R() { p=$1; shift; redis-cli -p $p -a appPw --no-auth-warning "$@"; }
for p in 6381 6382; do R $p ACL SETUSER hc on '>chkpw' '+ping' '+info' >/dev/null; done
'''


def setup(body, cfg, post=''):
    script = (COMMON + put('/srv/lab/hang.py', HANG_PY) + '\n' + put('/srv/lab/pc.py', PC_PY) + '\n' + body + '\n'
              + put(C, cfg) + f'\nhaproxy -D -f {C} -p /run/haproxy.pid; sleep 1\n' + post + '\n')
    return put('/tmp/.lab_c.sh', script) + '; sh /tmp/.lab_c.sh; rc=$?; rm -f /tmp/.lab_c.sh; exit $rc'


GLOBAL = f"global\n    stats socket {SOCK} mode 600 level admin\n\n"
RELOAD = f"haproxy -c -f {C} && haproxy -D -f {C} -p /run/haproxy.pid -sf $(cat /run/haproxy.pid)"
RUN = f'haproxy -c -q -f {C} && pgrep -x haproxy >/dev/null'
OK0 = chk('설정이 올바르고 HAProxy 가 떠 있다', RUN)
# 관리 소켓의 show stat 에서 프록시/서버의 상태 칸(18번째)
ST = f'st() {{ echo "show stat" | nc -U -w1 {SOCK} | awk -F, -v p="$1" -v s="$2" \'$1==p && $2==s {{print $18}}\'; }}; '
MDB = 'M() { mariadb --connect-timeout=3 -h127.0.0.1 "$@"; }; '
RW = 'R() { p=$1; shift; redis-cli -p $p -a "${PW:-appPw}" --no-auth-warning "$@" 2>&1; }; '
RELOAD_NOTE = (f'고친 뒤에는 `{RELOAD}` 로 다시 읽힙니다. 관리 소켓은 `echo "show stat" | nc -U {SOCK} | cut -d, -f1,2,18,37` 처럼 씁니다.')

b = SetBuilder(1472, 'HAProxy TCP 모드 운영 손연습: DB 앞 tcp 와 mysql-check, 비밀번호 걸린 Redis 주인 점검, 쉬는 연결이 끊길 때, 출발 주소마다 연결 수 제한, PROXY protocol',
               '진짜 MariaDB 와 Redis 앞에 HAProxy 를 TCP(L4) 모드로 둡니다. 웹은 http 그대로 두고 DB 프런트만 tcp 로 바꾸며 DB 를 아는 점검을 걸고, '
               '비밀번호가 걸린 Redis 에서 점검 전용 계정으로 주인만 고르고, 커넥션 풀의 쉬는 연결이 끊기는 시간 제한을 고치고, '
               '한 주소가 연결을 독차지하지 못하게 stick-table 로 막고, PROXY protocol 로 DB 가 원래 손님 주소를 보게 합니다.',
               'linux-db', '로드밸런서', 141, 96, '🔌',
               [{"title": "HAProxy 2.4 설정 설명서: option mysql-check", "url": "https://docs.haproxy.org/2.4/configuration.html#4-option%20mysql-check"},
                {"title": "HAProxy 2.4 설정 설명서: tcp-check send / expect", "url": "https://docs.haproxy.org/2.4/configuration.html#4.2-tcp-check%20expect"},
                {"title": "HAProxy 2.4 설정 설명서: timeout tunnel", "url": "https://docs.haproxy.org/2.4/configuration.html#4.2-timeout%20tunnel"},
                {"title": "HAProxy 2.4 설정 설명서: send-proxy", "url": "https://docs.haproxy.org/2.4/configuration.html#5.2-send-proxy"},
                {"title": "MariaDB: proxy_protocol_networks", "url": "https://mariadb.com/kb/en/proxy-protocol-support/"}], 1472)
b.use_case = 'MariaDB·Redis 같은 TCP 서비스 앞에 HAProxy 를 둘 때, 멈춘 DB 를 빼고 주인만 고르고 연결이 끊기거나 몰리지 않게, DB 가 원래 손님 주소를 보게 할 때 써요.'

# ---------- 1 DB 프런트를 tcp 로
WEB = "frontend web\n    bind *:8080\n    http-response set-header X-LB haproxy\n    default_backend web\n\nbackend web\n    server w1 127.0.0.1:9001\n\n"
CFG1 = (GLOBAL + "defaults\n    mode http\n    timeout connect 1s\n    timeout client 30s\n    timeout server 30s\n\n" + WEB
        + "frontend db\n    bind *:3306\n    default_backend mariadb\n\nbackend mariadb\n    balance roundrobin\n"
        "    server db1 127.0.0.1:3307 check inter 1s\n    server db2 127.0.0.1:3308 check inter 1s\n")
b.nt('DB 앞 프런트만 tcp 로 바꾸고, 포트만 열린 멈춘 DB 빼기',
     f'앱은 `127.0.0.1:3306`(HAProxy)으로 MariaDB 에 붙습니다. `{C}` 에는 웹(8080)과 DB(3306) 프런트가 함께 있고, 뒤 DB 는 `db1`(3307, 진짜 MariaDB)과 `db2`(3308)입니다. '
     '`db2` 는 프로세스가 멈춰서 **포트는 열려 있지만 아무 응답도 하지 않는** 상태입니다.\n\n'
     '지금은 `mariadb -h127.0.0.1 -P3306 -uapp -papp -e "select 1"` 이 접속부터 실패합니다. 다음을 모두 만족하게 고치세요.\n'
     '- 3306 으로 들어온 DB 연결이 **매번** 성공한다.\n'
     '- `db2` 는 설정에서 지우지 않는다(고쳐서 살아나면 다시 받아야 함). 대신 HAProxy 점검이 **MariaDB 가 실제로 말하는지** 보고 `db2` 를 DOWN 으로 뺀다.\n'
     '- 웹(8080)은 지금처럼 HTTP 로 다뤄서 응답에 `X-LB: haproxy` 헤더가 붙어야 한다.\n\n'
     '점검용 MariaDB 계정 `haproxy_check`(비밀번호 없음, `127.0.0.1` 에서만)는 없으니, 쓰려면 직접 만드세요(쓰지 않아도 됩니다). ' + RELOAD_NOTE,
     'defaults 의 `mode http` 를 물려받은 DB 프런트는 MariaDB 의 첫 인사(서버가 먼저 보내는 패킷)를 기다리는 대신 HTTP 요청을 기다립니다. '
     'mode 는 frontend·backend 마다 따로 적을 수 있습니다. 포트 점검(L4)은 "연결이 되는가"만 보므로 멈춘 프로세스도 UP 입니다. HAProxy 에는 MySQL 인사를 읽는 점검 옵션이 있습니다.',
     f"mariadb -h127.0.0.1 -P3306 -uapp -papp -e 'select 1'     # 실패: http 프록시가 DB 연결을 기다림\n"
     f"sed -i '/^frontend db/a\\    mode tcp' {C}\n"
     f"sed -i '/^backend mariadb/a\\    mode tcp\\n    option mysql-check user haproxy_check' {C}\n"
     "mariadb -e \"CREATE USER IF NOT EXISTS haproxy_check@'127.0.0.1'\"\n"
     f"{RELOAD}\nsleep 4\n"
     f"echo 'show stat' | nc -U {SOCK} | cut -d, -f1,2,18,37     # db1 UP L7OK, db2 DOWN L7TOUT\n"
     "for i in 1 2 3 4; do mariadb -h127.0.0.1 -P3306 -uapp -papp -N -e 'select 1'; done\n\n"
     "# DB·Redis 처럼 HTTP 가 아닌 프로토콜은 프런트와 백엔드 모두 mode tcp 여야 한다. defaults 를 tcp 로 바꾸면 웹이 http 기능(헤더 고치기)을 잃는다\n"
     "# mysql-check 는 서버 인사 패킷을 읽고(user 를 주면 로그인·QUIT 까지 해서) 판단하므로 포트만 열린 멈춘 DB 를 뺀다",
     setup(DBUP + "mariadb -e \"DROP USER IF EXISTS haproxy_check@'127.0.0.1'\"\n(setsid etude-httpd 9001 web </dev/null >/dev/null 2>&1 &)\npy hang.py 3308\nwaitport 9001; waitport 3308", CFG1),
     [OK0,
      chk('3306 으로 DB 연결 8번이 모두 성공한다',
          MDB + ST + 'i=0; while [ "$(st mariadb db2)" != DOWN ] && [ $i -lt 8 ]; do sleep 1; i=$((i+1)); done; '
          'n=0; for k in 1 2 3 4 5 6 7 8; do [ "$(M -P3306 -uapp -papp -N -e "select sum(amount) from shop.orders" 2>/dev/null)" = 4600 ] && n=$((n+1)); done; [ "$n" = 8 ]'),
      chk('db2 는 설정에 남아 있고 두 서버의 점검 상태가 맞다', ST + '[ "$(st mariadb db2)" = DOWN ] && [ "$(st mariadb db1)" = UP ]'),
      chk('웹 응답에는 여전히 X-LB 헤더가 붙는다', 'curl -s --max-time 3 -D - -o /dev/null localhost:8080/ | grep -iq "^x-lb: *haproxy"')])

# ---------- 2 비밀번호 걸린 Redis 에서 주인만
CFG2 = (GLOBAL + "defaults\n    mode tcp\n    timeout connect 1s\n    timeout client 30s\n    timeout server 30s\n\n"
        "frontend redis\n    bind *:6379\n    default_backend redis_master\n\nbackend redis_master\n    option tcp-check\n"
        "    tcp-check send PING\\r\\n\n    tcp-check expect string +PONG\n    tcp-check send info\\ replication\\r\\n\n    tcp-check expect string role:master\n"
        "    tcp-check send QUIT\\r\\n\n    tcp-check expect string +OK\n"
        "    server r1 127.0.0.1:6381 check inter 1s fall 2 rise 2\n    server r2 127.0.0.1:6382 check inter 1s fall 2 rise 2\n")
# 지금 주인을 찾고(없으면 6381), 다른 쪽을 주인으로 바꾼다
FLIP = ('m=6381; R 6382 info replication | grep -q "role:master" && m=6382; [ $m = 6381 ] && o=6382 || o=6381; '
        'R $o replicaof no one >/dev/null; R $m replicaof 127.0.0.1 $o >/dev/null; ')
b.nt('비밀번호 걸린 Redis 에서 점검 전용 계정으로 주인만 고르기',
     f'앱은 `127.0.0.1:6379`(HAProxy)로 Redis 에 씁니다. 뒤에는 `r1`(6381)과 `r2`(6382)가 있고 지금은 **r2 가 주인(master)**, r1 은 복제본입니다. 두 Redis 모두 비밀번호(`appPw`)가 걸려 있습니다.\n\n'
     f'`{C}` 의 점검은 PING 과 `info replication` 으로 주인을 고르게 짜여 있는데, **두 서버가 모두 DOWN** 이라 앱이 붙지 못합니다.\n\n'
     '- 점검을 고쳐 **지금 주인에게만** 연결이 가게 하세요. 주인이 바뀌면 몇 초 안에 따라가야 합니다.\n'
     '- 점검에는 앱 비밀번호 대신 **점검 전용 계정 `hc`(비밀번호 `chkpw`, ping·info 만 허용)**를 쓰세요. 그래야 앱 비밀번호를 바꿔도 점검이 깨지지 않습니다.\n\n'
     '확인: `redis-cli -p 6379 -a appPw --no-auth-warning set k 1`. 채점은 주인을 다른 서버로 바꿔 보고, 앱 비밀번호를 잠깐 바꿔 봅니다. ' + RELOAD_NOTE,
     '관리 소켓의 `show stat` 37번째 칸(check_status)과 `redis-cli -p 6382 -a appPw ping` 을 비교해 보세요. 비밀번호가 걸린 Redis 는 로그인 전 명령에 `-NOAUTH` 로 답합니다. '
     'Redis 6 의 `AUTH 사용자 비밀번호` 는 ACL 계정으로 로그인하고 `+OK` 를 돌려줍니다. tcp-check 는 적은 순서대로 보내고 기다립니다(공백은 `\\ `).',
     f"echo 'show stat' | nc -U {SOCK} | cut -d, -f1,2,18,37    # r1·r2 DOWN\n"
     "printf 'PING\\r\\n' | nc -q1 127.0.0.1 6382                  # -NOAUTH Authentication required.\n"
     f"sed -i 's/^    option tcp-check$/&\\n    tcp-check send AUTH\\\\ hc\\\\ chkpw\\\\r\\\\n\\n    tcp-check expect string +OK/' {C}\n"
     f"grep -n tcp-check {C}\n{RELOAD}\nsleep 3\n"
     f"echo 'show stat' | nc -U {SOCK} | cut -d, -f1,2,18,37    # r2 UP, r1 DOWN(role:slave)\n"
     "redis-cli -p 6379 -a appPw --no-auth-warning set k 1\n\n"
     "# 점검도 하나의 Redis 손님이라 비밀번호가 걸리면 AUTH 부터 해야 한다. 첫 expect 가 실패하면 그 서버는 DOWN 이다\n"
     "# 점검에 앱(default) 비밀번호를 적으면 비밀번호를 돌릴 때마다 점검이 모두 깨진다. 최소 권한 ACL 계정을 따로 둔다",
     setup(REDISUP + "R 6381 replicaof 127.0.0.1 6382 >/dev/null", CFG2,
           ST + 'i=0; while [ "$(st redis_master r2)" != DOWN ] && [ $i -lt 30 ]; do sleep 0.3; i=$((i+1)); done'),
     [OK0,
      chk('지금 6379 로 쓰기가 되고, 점검 상태가 복제 역할과 맞다', RW + ST + 'i=0; while [ "$(R 6379 set w0 1)" != OK ] && [ $i -lt 6 ]; do sleep 1; i=$((i+1)); done; t=$(od -An -N4 -tu4 /dev/urandom | tr -d " "); [ "$(R 6379 set w1 $t)" = OK ] && m=r1 && mp=6381 && { R 6382 info replication | grep -q role:master && m=r2 && mp=6382; true; } && [ "$(R $mp get w1)" = "$t" ] && [ "$(st redis_master $m)" = UP ] && [ "$(st redis_master r1)$(st redis_master r2)" != UPUP ]'),
      chk('주인을 다른 서버로 바꾸면 몇 초 안에 새 주인으로 쓴다',
          RW + FLIP + 't=$(od -An -N4 -tu4 /dev/urandom | tr -d " "); i=0; while [ "$(R 6379 set w2 $t)" != OK ] && [ $i -lt 8 ]; do sleep 1; i=$((i+1)); done; [ "$(R $o get w2)" = "$t" ]'),
      chk('앱 비밀번호를 바꿔도 점검이 주인을 계속 UP 으로 본다',
          RW + ST + 'for p in 6381 6382; do R $p config set masterauth newPw9 >/dev/null; R $p config set requirepass newPw9 >/dev/null; done; sleep 4; '
          'PW=newPw9; t=$(od -An -N4 -tu4 /dev/urandom | tr -d " "); r=$(R 6379 set w3 $t); s1=$(st redis_master r1); s2=$(st redis_master r2); '
          'for p in 6381 6382; do R $p config set requirepass appPw >/dev/null; PW=appPw; R $p config set masterauth appPw >/dev/null; PW=newPw9; done; PW=appPw; '
          '[ "$r" = OK ] && [ "$s1$s2" = UPDOWN -o "$s1$s2" = DOWNUP ]')])

# ---------- 3 쉬는 연결이 끊긴다
CFG3 = (GLOBAL + "defaults\n    mode tcp\n    timeout connect 1s\n    timeout client 3s\n    timeout server 3s\n\n"
        "listen db\n    bind *:3306\n    server db1 127.0.0.1:3307 check inter 2s\n")
IDLE = ('M() { mariadb --connect-timeout=3 --skip-reconnect -h127.0.0.1 "$@"; }; '
        'out=$( (echo "select connection_id();"; sleep 9; echo "select connection_id();") | M -P3306 -uapp -papp -N 2>&1); ')
b.nt('커넥션 풀이 잠깐 쉬고 나면 "Lost connection" 이 날 때',
     f'앱의 커넥션 풀은 DB 연결을 열어 두고 **최대 9초** 쉬었다가 다시 씁니다(실제 운영의 몇 분을 줄인 값). 그런데 HAProxy(`127.0.0.1:3306`)를 거치면, 쉬고 난 첫 쿼리가 '
     '`ERROR 2013 (HY000): Lost connection to server during query` 로 실패합니다. MariaDB 의 `wait_timeout` 은 8시간이라 DB 가 끊은 것이 아닙니다.\n\n'
     f'`{C}` 를 고쳐 **9초 쉰 연결로도 쿼리가 같은 연결에서 성공**하게 하세요. 연결을 맺는 단계의 제한(`timeout connect 1s`)은 그대로 둡니다.\n\n'
     '재현: `(echo "select connection_id();"; sleep 9; echo "select connection_id();") | mariadb --skip-reconnect -h127.0.0.1 -P3306 -uapp -papp -N`. ' + RELOAD_NOTE,
     'tcp 모드에서 HAProxy 는 양쪽이 모두 조용한 연결을 시간 제한으로 끊습니다. 한쪽 제한만 올려 보고 재현 명령을 다시 돌려 보세요. 연결이 통로(tunnel)가 된 뒤 쓰는 제한이 따로 있습니다.',
     f"sed -i 's/^    timeout client 3s$/    timeout client 1h/' {C}; {RELOAD}\n"
     "(echo 'select connection_id();'; sleep 9; echo 'select connection_id();') | mariadb --skip-reconnect -h127.0.0.1 -P3306 -uapp -papp -N   # 그래도 끊긴다\n"
     f"sed -i 's/^    timeout client 1h$/    timeout client 3s/; s/^    timeout server 3s$/&\\n    timeout tunnel 1h/' {C}; {RELOAD}\n"
     "(echo 'select connection_id();'; sleep 9; echo 'select connection_id();') | mariadb --skip-reconnect -h127.0.0.1 -P3306 -uapp -papp -N   # 같은 번호 두 번\n\n"
     "# 조용한 연결은 timeout client 와 server 중 짧은 쪽에 끊긴다. 하나만 올리면 다른 쪽이 끊는다\n"
     "# timeout tunnel 은 연결이 이어진 뒤 client·server 대신 쓰인다. 풀의 최대 쉬는 시간보다 길게, DB wait_timeout 보다는 짧게 잡는다",
     setup(DBUP, CFG3),
     [OK0,
      chk('9초 쉰 연결에서 두 번째 쿼리가 같은 연결로 성공한다',
          IDLE + 'n=$(echo "$out" | grep -cE "^[0-9]+$"); u=$(echo "$out" | grep -E "^[0-9]+$" | sort -u | wc -l); [ "$n" = 2 ] && [ "$u" = 1 ]'),
      chk('연결 맺기 제한은 처음 값 그대로다',
          'haproxy -c -q -f ' + C + ' && [ "$(sed "s/#.*//" ' + C + ' | grep -Ec "^[[:space:]]*timeout[[:space:]]+connect[[:space:]]")" = 1 ] && sed "s/#.*//" ' + C + ' | grep -Eq "^[[:space:]]*timeout[[:space:]]+connect[[:space:]]+(1s|1000ms|1000)[[:space:]]*$"')])

# ---------- 4 출발 주소마다 동시 연결 3개
CFG4 = (GLOBAL + "defaults\n    mode tcp\n    timeout connect 1s\n    timeout client 30s\n    timeout server 30s\n\n"
        "frontend redis\n    bind *:6379\n    default_backend redis\n\nbackend redis\n    server r1 127.0.0.1:6381 check inter 2s\n")
HOLD = ('pkill -x nc 2>/dev/null; rm -f /var/tmp/.lab_h*; for k in 1 2 3; do ( (printf "AUTH appPw\\r\\nPING\\r\\n"; sleep 6) | nc -s 127.0.0.7 127.0.0.1 6379 > /var/tmp/.lab_h$k 2>&1 & ); done; sleep 1; '
        'one() { printf "AUTH appPw\\r\\nPING\\r\\n" | nc -s $1 -w2 127.0.0.1 6379 2>/dev/null | grep -c "+PONG"; }; ')
b.nt('한 주소가 Redis 연결을 독차지하지 못하게 (stick-table)',
     f'`127.0.0.1:6379`(HAProxy) 뒤의 Redis(6381)는 여러 서버가 함께 씁니다. 한 주소가 연결을 독차지하면 다른 서버가 붙지 못할 수 있습니다. 지난밤 한 배치 서버가 연결을 닫지 않는 버그로 연결을 수백 개 열어, **다른 서버들까지** 느려지고 연결이 밀렸습니다.\n\n'
     f'`{C}` 의 HAProxy 에서 **출발 주소 하나당 동시 연결을 3개까지만** 받고, 넘는 연결은 바로 끊게 하세요. 다른 주소에서 오는 연결은 영향을 받지 않아야 하고, 연결이 닫히면 그 주소는 다시 붙을 수 있어야 합니다. Redis 설정(`maxclients`)은 바꾸지 않습니다.\n\n'
     '이 컨테이너의 `127.0.0.x` 주소는 모두 자기 자신이라, `nc -s 127.0.0.7 127.0.0.1 6379` 처럼 출발 주소를 골라 다른 서버인 척 붙을 수 있습니다. '
     '예: `printf "AUTH appPw\\r\\nPING\\r\\n" | nc -s 127.0.0.7 -w2 127.0.0.1 6379`. ' + RELOAD_NOTE,
     'frontend 에 출발 주소(src)를 키로 하고 "지금 연결 수" 를 세는 stick-table 을 두고, 연결이 들어오는 순간(`tcp-request connection`) 그 표에 기록한 뒤, 센 값이 3 을 넘으면 거절합니다. '
     '`maxconn` 은 모든 손님을 합친 수라서 이 문제에 맞지 않습니다.',
     f"sed -i '/^frontend redis/a\\    stick-table type ip size 100k expire 30s store conn_cur\\n    tcp-request connection track-sc0 src\\n    tcp-request connection reject if {{ sc0_conn_cur gt 3 }}' {C}\n"
     f"{RELOAD}\n"
     "for k in 1 2 3 4; do (printf 'AUTH appPw\\r\\nPING\\r\\n'; sleep 5) | nc -s 127.0.0.7 127.0.0.1 6379 & done; sleep 1\n"
     f"echo 'show table redis' | nc -U {SOCK}                       # key=127.0.0.7 conn_cur=3 (네 번째는 거절)\n"
     "printf 'AUTH appPw\\r\\nPING\\r\\n' | nc -s 127.0.0.8 -w2 127.0.0.1 6379   # 다른 주소는 +PONG\n\n"
     "# conn_cur 는 지금 열린 연결 수다. tcp-request connection 단계에서 거절하면 TLS·버퍼 일 없이 가장 싸게 끊는다\n"
     "# 세는 표(track-sc0)가 거절 규칙보다 먼저 와야 sc0_conn_cur 에 값이 있다",
     setup(REDISUP, CFG4),
     [OK0,
      chk('같은 주소에서 연결 3개는 받고 네 번째는 바로 끊는다',
          HOLD + 'a=$(cat /var/tmp/.lab_h1 /var/tmp/.lab_h2 /var/tmp/.lab_h3 | grep -c "+PONG"); d=$(one 127.0.0.7); pkill -x nc 2>/dev/null; [ "$a" = 3 ] && [ "$d" = 0 ]'),
      chk('그동안 다른 주소에서는 붙을 수 있고, 연결이 닫히면 그 주소도 다시 붙는다',
          HOLD + 'o=$(one 127.0.0.8); pkill -x nc 2>/dev/null; sleep 0.5; again=$(one 127.0.0.7); [ "$o" = 1 ] && [ "$again" = 1 ]'),
      chk('Redis 의 maxclients 는 그대로다', '[ "$(redis-cli -p 6381 -a appPw --no-auth-warning config get maxclients | tail -1)" = 10000 ]')])

# ---------- 5 PROXY protocol
CFG5 = (GLOBAL + "defaults\n    mode tcp\n    timeout connect 1s\n    timeout client 30s\n    timeout server 30s\n\n"
        "listen db\n    bind *:3306\n    server db1 127.0.0.1:3307 check inter 2s\n")
PCS = "py pc.py 127.0.0.5 4405; py pc.py 127.0.0.6 4406; waitport 4405; waitport 4406"
b.nt('MariaDB 가 HAProxy 뒤에서도 원래 손님 주소를 보게 (PROXY protocol)',
     'MariaDB(3307)에는 리포트 계정 `report` 가 **사무실 리포트 PC(127.0.0.5) 에서만** 로그인하도록 `report@127.0.0.5` 로 만들어져 있습니다. 그런데 DB 앞에 HAProxy(3306)를 두자, '
     'MariaDB 에게는 모든 연결이 HAProxy 주소(127.0.0.1)에서 온 것으로 보여 리포트 PC 도 `Access denied` 를 받습니다.\n\n'
     '이 컨테이너의 `/srv/lab/pc.py` 가 두 PC 를 흉내 냅니다. `127.0.0.1:4405` 로 붙으면 **리포트 PC(127.0.0.5)**, `4406` 으로 붙으면 **다른 PC(127.0.0.6)** 에서 HAProxy 3306 으로 붙은 것이 됩니다.\n'
     '예: `mariadb -h127.0.0.1 -P4405 -ureport -prp -e "select user()"`\n\n'
     '- 계정의 호스트 제한은 그대로 두고(`report` 를 `%` 나 `127.0.0.1` 로 더 만들지 않음), HAProxy 가 원래 주소를 MariaDB 에 넘기게 하세요. 리포트 PC 는 로그인되고 다른 PC 는 거부돼야 합니다.\n'
     '- MariaDB 쪽 설정은 지금 바로 적용하고, 다시 시작해도 남게 `/etc/mysql/mariadb.conf.d/99-lab.cnf` 에도 적으세요. 앱 계정(`app`, 127.0.0.1)은 계속 3306 으로 붙어야 합니다.\n\n'
     '서버 쪽 MariaDB 는 `mariadb`(루트, 소켓 접속)로 다룹니다. ' + RELOAD_NOTE,
     'HAProxy 의 server 줄에는 연결 맨 앞에 원래 주소를 적은 머리말(PROXY protocol)을 붙여 보내는 옵션이 있습니다. 받는 쪽이 그 머리말을 기대하지 않으면 첫 바이트부터 이상한 패킷이 됩니다. '
     'MariaDB 문서의 "Proxy Protocol Support" 에서 머리말을 믿어 줄 주소를 정하는 시스템 변수를 찾으세요.',
     "mariadb -h127.0.0.1 -P4405 -ureport -prp -e 'select 1'     # Access denied for user 'report'@'127.0.0.1'\n"
     "mariadb -e \"SET GLOBAL proxy_protocol_networks='127.0.0.1'\"\n"
     "printf 'proxy-protocol-networks = 127.0.0.1\\n' >> /etc/mysql/mariadb.conf.d/99-lab.cnf\n"
     f"sed -i 's/^    server db1 127.0.0.1:3307 check/& send-proxy/' {C}\n{RELOAD}\n"
     "mariadb -h127.0.0.1 -P4405 -ureport -prp -e \"select user(), host from information_schema.processlist where id = connection_id()\"   # 127.0.0.5\n"
     "mariadb -h127.0.0.1 -P4406 -ureport -prp -e 'select 1'     # 다른 PC 는 거부\n\n"
     "# send-proxy 는 연결 맨 앞에 'PROXY TCP4 원래주소 ...' 한 줄을 붙인다. 받는 쪽은 믿을 수 있는 앞단 주소에서 온 머리말만 받아들여야 한다(아무나 주소를 꾸밀 수 있으므로)\n"
     "# 기본 점검(check)은 TCP 연결만 되면 성공으로 친다. DB 가 머리말을 거절해도 UP 으로 보이니 실제로 접속해 확인한다",
     setup(DBUP, CFG5, PCS),
     [OK0,
      chk('리포트 PC 는 로그인되고 MariaDB 가 그 연결을 127.0.0.5 에서 온 것으로 본다',
          MDB + '[ "$(M -P4405 -ureport -prp -N -e "select substring_index(host, \':\', 1) from information_schema.processlist where id = connection_id()" 2>/dev/null)" = 127.0.0.5 ]'),
      chk('다른 PC 는 거부되고 report 계정은 127.0.0.5 하나뿐이다',
          MDB + '! M -P4406 -ureport -prp -N -e "select 1" >/dev/null 2>&1 && [ "$(mariadb -N -e "select group_concat(host) from mysql.user where user = \'report\'")" = 127.0.0.5 ]'),
      chk('앱 계정은 3306 으로 계속 붙고 HAProxy 점검도 통과한다',
          MDB + ST + '[ "$(M -P3306 -uapp -papp -N -e "select sum(amount) from shop.orders" 2>/dev/null)" = 4600 ] && [ "$(st db db1)" = UP ]'),
      chk('MariaDB 설정 파일에도 남겨 다시 시작해도 유지된다',
          'my_print_defaults --mysqld 2>/dev/null | grep -Eq "^--proxy[-_]protocol[-_]networks=.*127\\.0\\.0\\.1"')])

# ---------- 6 choice
b.choice('send-proxy 만 붙이고 DB 는 그대로 두었을 때',
         'HAProxy 의 `server db1 127.0.0.1:3307 check send-proxy` 로 바꾸고 다시 읽었는데, MariaDB 의 `proxy_protocol_networks` 는 비워 둔 채입니다. 3306 으로 붙는 앱에는 어떤 일이 생길까요?',
         'send-proxy 는 연결 맨 앞에 무엇을 보내는지, 그리고 MariaDB 가 그 바이트를 무엇으로 읽는지 생각해 보세요.',
         ['MariaDB 가 머리말을 알아보지만 믿는 주소 목록에 HAProxy 가 없어 거절하므로, 앱 접속이 ERROR 1130 으로 실패한다',
          'MariaDB 가 모르는 머리말은 건너뛰고 읽으므로 앱은 붙고, 손님 주소만 예전처럼 127.0.0.1 로 남는다',
          'HAProxy 점검이 먼저 실패해 db1 이 DOWN 이 되므로, 앱은 MariaDB 까지 가지 못하고 연결을 바로 거절받는다',
          'HAProxy 가 시작할 때 뒤 서버가 PROXY protocol 을 지원하는지 물어보고, 모르면 머리말 없이 보내 그대로 붙는다'], 0,
         '`send-proxy` 는 실제 데이터 전에 `PROXY TCP4 원래주소 ...` 한 줄을 보냅니다. MariaDB 10.6 은 이 머리말을 알아보지만, 보낸 주소가 `proxy_protocol_networks` 에 없으면 믿지 않고 거절해 앱은 '
         '`ERROR 1130 (HY000): Proxy header is not accepted from 127.0.0.1` 을 받습니다. 머리말을 무시하고 붙여 주는 기능도, 지원 여부를 미리 묻는 협상도 없습니다. '
         '점검(`check`)은 머리말도 함께 보내지만 TCP 연결만 되면 성공으로 치므로 db1 은 UP 으로 남아, "점검은 초록인데 앱만 실패" 하는 모습이 됩니다. 그래서 받는 쪽 설정을 먼저 켜고 send-proxy 를 붙입니다.')

# ---------- 7 fill
b.fill('동시 연결 수가 아니라 연결 빈도로 막기',
       '4번은 출발 주소마다 **지금 열린 연결 수**를 셌습니다. 이번에는 연결을 열자마자 닫기를 되풀이하는 클라이언트를 막으려고, **10초 동안 새로 연 연결 수**가 20 을 넘는 주소를 거절하려 합니다. 빈칸에 들어갈 값을 고르세요.',
       '열려 있는 수가 아니라 일정 시간 동안의 "비율" 을 세는 저장 값입니다. 괄호 안이 세는 기간입니다.',
       'frontend redis\n    bind *:6379\n    stick-table type ip size 100k expire 30s store {0}(10s)\n    tcp-request connection track-sc0 src\n    tcp-request connection reject if { sc0_conn_rate gt 20 }\n    default_backend redis',
       ['conn_rate', 'conn_cur', 'http_req_rate', 'sess_cnt'], [0],
       '`conn_rate(기간)` 은 그 기간 동안 들어온 연결 수를 세고, `sc0_conn_rate` 로 읽습니다. `conn_cur` 는 지금 열린 연결 수라 열고 바로 닫는 클라이언트는 늘 0~1 이고, 기간을 받지 않습니다. '
       '`http_req_rate` 는 HTTP 요청 수라 tcp 모드의 Redis 에는 쌓이지 않습니다. `sess_cnt` 는 기간 없이 누적만 하는 수라 시간이 지나면 정상 클라이언트까지 막게 됩니다.')

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import plain
plain(b, {
    1: '''mariadb -h127.0.0.1 -P3306 -uapp -papp -e 'select 1'     # 실패: http 프록시가 DB 연결을 기다림

# DB 는 HTTP 가 아니므로 이 프런트만 tcp 로 받는다
```edit /srv/haproxy/haproxy.cfg
 frontend db
+    mode tcp
     bind *:3306
```

# 받는 쪽과 넘기는 쪽의 mode 는 같아야 한다. mysql-check 는 이 계정으로 DB 에 실제로 로그인해 본다
```edit /srv/haproxy/haproxy.cfg
 backend mariadb
+    mode tcp
+    option mysql-check user haproxy_check
     balance roundrobin
```

# 점검이 쓸 계정을 만든다. 비밀번호도 권한도 주지 않는다
mariadb -e "CREATE USER IF NOT EXISTS haproxy_check@'127.0.0.1'"
haproxy -c -f /srv/haproxy/haproxy.cfg && haproxy -D -f /srv/haproxy/haproxy.cfg -p /run/haproxy.pid -sf $(cat /run/haproxy.pid)
sleep 4; echo 'show stat' | nc -U /run/haproxy.sock | cut -d, -f1,2,18,37     # db1 UP L7OK, db2 DOWN L7TOUT
for i in 1 2 3 4; do mariadb -h127.0.0.1 -P3306 -uapp -papp -N -e 'select 1'; done

# DB·Redis 처럼 HTTP 가 아닌 프로토콜은 프런트와 백엔드 모두 mode tcp 여야 한다. defaults 를 tcp 로 바꾸면 웹이 http 기능(헤더 고치기)을 잃는다
# mysql-check 는 서버 인사 패킷을 읽고(user 를 주면 로그인·QUIT 까지 해서) 판단하므로 포트만 열린 멈춘 DB 를 뺀다''',
    2: '''echo 'show stat' | nc -U /run/haproxy.sock | cut -d, -f1,2,18,37    # r1·r2 DOWN
printf 'PING\\r\\n' | nc -q1 127.0.0.1 6382                  # -NOAUTH Authentication required.

# 비밀번호가 걸려 있어 PING 앞에 로그인부터 해야 한다. 점검 전용 계정(hc)으로 AUTH 를 보내고 +OK 를 기다린다
```edit /srv/haproxy/haproxy.cfg
     option tcp-check
+    tcp-check send AUTH\\ hc\\ chkpw\\r\\n
+    tcp-check expect string +OK
     tcp-check send PING\\r\\n
```

haproxy -c -f /srv/haproxy/haproxy.cfg && haproxy -D -f /srv/haproxy/haproxy.cfg -p /run/haproxy.pid -sf $(cat /run/haproxy.pid)
sleep 3; echo 'show stat' | nc -U /run/haproxy.sock | cut -d, -f1,2,18,37    # r2 UP, r1 DOWN(role:slave)
redis-cli -p 6379 -a appPw --no-auth-warning set k 1

# 점검도 하나의 Redis 손님이라 비밀번호가 걸리면 AUTH 부터 해야 한다. 첫 expect 가 실패하면 그 서버는 DOWN 이다
# 점검에 앱(default) 비밀번호를 적으면 비밀번호를 돌릴 때마다 점검이 모두 깨진다. 최소 권한 ACL 계정을 따로 둔다''',
    3: '''# client 와 server 가 모두 3초라, 3초만 조용해도 연결이 끊긴다.
# tunnel 은 이미 이어진 연결에 두 값 대신 쓰인다. 이것만 길게 잡으면 다른 제한은 그대로 둘 수 있다
```edit /srv/haproxy/haproxy.cfg
     timeout server 3s
+    timeout tunnel 1h
 
```

haproxy -c -f /srv/haproxy/haproxy.cfg && haproxy -D -f /srv/haproxy/haproxy.cfg -p /run/haproxy.pid -sf $(cat /run/haproxy.pid)
(echo 'select connection_id();'; sleep 9; echo 'select connection_id();') | mariadb --skip-reconnect -h127.0.0.1 -P3306 -uapp -papp -N   # 같은 번호가 두 번 나온다

# 조용한 연결은 timeout client 와 server 중 짧은 쪽에 끊긴다. 하나만 올리면 다른 쪽이 끊는다
# timeout tunnel 은 연결이 이어진 뒤 client·server 대신 쓰인다. 풀의 최대 쉬는 시간보다 길게, DB wait_timeout 보다는 짧게 잡는다''',
    4: '''# 주소마다 지금 열린 연결 수(conn_cur)를 세는 표를 만들고, 3개를 넘으면 거절한다.
# 세는 줄(track-sc0)이 거절하는 줄보다 먼저 와야 한다
```edit /srv/haproxy/haproxy.cfg
 frontend redis
+    stick-table type ip size 100k expire 30s store conn_cur
+    tcp-request connection track-sc0 src
+    tcp-request connection reject if { sc0_conn_cur gt 3 }
     bind *:6379
```

haproxy -c -f /srv/haproxy/haproxy.cfg && haproxy -D -f /srv/haproxy/haproxy.cfg -p /run/haproxy.pid -sf $(cat /run/haproxy.pid)
for k in 1 2 3 4; do (printf 'AUTH appPw\\r\\nPING\\r\\n'; sleep 5) | nc -s 127.0.0.7 127.0.0.1 6379 & done; sleep 1; echo 'show table redis' | nc -U /run/haproxy.sock                       # key=127.0.0.7 conn_cur=3 (네 번째는 거절)
printf 'AUTH appPw\\r\\nPING\\r\\n' | nc -s 127.0.0.8 -w2 127.0.0.1 6379   # 다른 주소는 +PONG

# conn_cur 는 지금 열린 연결 수다. tcp-request connection 단계에서 거절하면 TLS·버퍼 일 없이 가장 싸게 끊는다
# 세는 표(track-sc0)가 거절 규칙보다 먼저 와야 sc0_conn_cur 에 값이 있다''',
    5: '''mariadb -h127.0.0.1 -P4405 -ureport -prp -e 'select 1'     # Access denied for user 'report'@'127.0.0.1'
# DB 에는 HAProxy(127.0.0.1)가 알려 주는 주소를 믿으라고 한다. 지금 바로 반영한다
mariadb -e "SET GLOBAL proxy_protocol_networks='127.0.0.1'"

# 다시 켠 뒤에도 남게 DB 설정 파일에도 적는다
```edit /etc/mysql/mariadb.conf.d/99-lab.cnf
 skip-name-resolve
+proxy-protocol-networks = 127.0.0.1
```

# DB 서버 줄에 send-proxy 를 붙인다. 연결 맨 앞에 원래 손님 주소를 적어 보낸다
```edit /srv/haproxy/haproxy.cfg
     bind *:3306
-    server db1 127.0.0.1:3307 check inter 2s
+    server db1 127.0.0.1:3307 check send-proxy inter 2s
```

haproxy -c -f /srv/haproxy/haproxy.cfg && haproxy -D -f /srv/haproxy/haproxy.cfg -p /run/haproxy.pid -sf $(cat /run/haproxy.pid)
mariadb -h127.0.0.1 -P4405 -ureport -prp -e "select user(), host from information_schema.processlist where id = connection_id()"   # 127.0.0.5
mariadb -h127.0.0.1 -P4406 -ureport -prp -e 'select 1'     # 다른 PC 는 거부

# send-proxy 는 연결 맨 앞에 'PROXY TCP4 원래주소 ...' 한 줄을 붙인다. 받는 쪽은 믿을 수 있는 앞단 주소에서 온 머리말만 받아들여야 한다(아무나 주소를 꾸밀 수 있으므로)
# 기본 점검(check)은 TCP 연결만 되면 성공으로 친다. DB 가 머리말을 거절해도 UP 으로 보이니 실제로 접속해 확인한다''',
})

if __name__ == '__main__':
    preview(b)
