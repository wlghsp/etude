import sys, os, base64, hashlib; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 820: MariaDB 운영 실습 6 (단원 20 "MariaDB 운영 기초" 의 실습 짝). 방향(사용자 결정): SQL 을 쓰는 연습이 아니라, 서버의 실제 상태(설정 파일·계정 목록·로그 파일·소켓)를 읽고 가장 작은 변경으로 고치는 판단.
# 비교한 세트(데이터베이스 분야 터미널 과제 전체를 DB 에서 질의했고, 같은 도구·같은 상황을 title/description/solution 에서 LIKE 로 찾았다):
#   502·503·506·507·513·514·524·559·560·561·657·665·707·727·742·768·772·773·784·793·800·801·802·810·815 와 단원 20 퀴즈(109·158·332·402·403·507·524·559) 및 이번 라운드 형제(816~819).
# 이 세트의 과제와 새 각도:
#  1 서버가 재시작 뒤에도 설정 두 개를 안 읽는다: 확장자가 .cnf 가 아닌 파일, 서버 버전과 다른 [mariadbd-10.5] 구역 (793:8 은 '같은 옵션이 두 파일에 있을 때 누가 이기나' 객관식, 514·793:5 는 시작하지 못하는 서버. 여기는 서버가 정상으로 뜨면서 파일을 조용히 무시하는 경우)
#  2 슬로우 로그는 켜져 있고 기준도 1초로 바꿨는데 앱의 쿼리만 안 남는다: 앱 연결은 SET GLOBAL 이전에 맺어져 옛 값을 가진 세션 (506·513·727:4 는 로그를 켜거나 보관하는 과제. 506 의 설명에 '새 연결부터 적용된다' 한 줄이 있을 뿐 그것이 원인인 과제는 없다)
#  3 같은 서버 안에서만 ERROR 1045: 이름 없는 계정(''@'localhost')이 app 을 가린다 (524:8 은 익명 계정을 보안 점검으로 정리, 793:1 은 같은 이름의 'app'@'localhost' 가 'app'@'%' 를 가림. 여기는 로그인 실패를 USER() 와 CURRENT_USER() 로 읽어 가려 내는 과제)
#  4 skip_name_resolve 를 켠 뒤 호스트 이름으로 만든 계정이 ERROR 1130 (507·793:1 은 이름이 아니라 위치 패턴. 이름 조회를 끈 서버에서는 호스트 이름 계정이 못 쓰이고 IP 로 바꿔야 한다. 넓은 패턴으로 풀면 안 된다)
#  5 서버는 떠 있는데 mariadb 만 ERROR 2002: 서버 소켓 경로를 [mysqld] 에서만 바꿔 클라이언트 기본 경로와 어긋남 (514:1·793:5 는 서버가 안 뜨는 문제, 524 는 TCP 노출. 소켓 경로 불일치 과제는 없다)
#  6 unix_socket 인증 계정에 비밀번호로 접속하는 도구가 ERROR 1698 (DB 의 quest 에 unix_socket·IDENTIFIED VIA 는 한 건도 없다. OS 사용자 로그인은 지키면서 비밀번호 인증을 추가)
#  7 데이터 폴더가 커지는데 일반 로그 파일은 안 보인다: log_output=TABLE 의 mysql/general_log.CSV (707:1 은 조사용으로 일반 로그 표를 켜고 끄는 과제, 707:9 는 객관식. 디스크 점검에서 표 파일을 찾아 끄고 되돌려 받는 과제는 없다)
#  8 보관 기간을 3일로 줄였다는데 오래된 binlog 가 그대로: 만료는 로그가 바뀔 때(회전)와 시작할 때만 일어나고, 설정 파일에는 여전히 10일 (513:4 는 PURGE 로 바로 정리, 772 는 보관 기간이 너무 짧아 잃은 경우, 793:10 은 replica 위치를 읽고 지우는 순서 퀴즈)
# 객관식(MySQL 문서의 SET PERSIST 가 MariaDB 10.6 에서 하는 일: 158·665 는 SET GLOBAL 이 재시작에 사라진다는 것만), 빈칸(변수 값이 어느 파일에서 왔는지 보여 주는 열: 707:6 은 출처 종류만),
# 순서(거부된 로그인의 원인을 좁혀 고치는 순서: 332·507 의 순서 문제는 계정을 만드는 쪽)

def put(path, text):
    return f"echo {base64.b64encode(text.encode()).decode()} | base64 -d > {path}"

b = SetBuilder(820, 'MariaDB 운영 실습 6: 조용히 무시되는 설정 파일, 앱 연결에만 안 남는 슬로우 로그, 이름 없는 계정이 가린 로그인, 이름 조회를 끈 뒤의 접속 거부, 어긋난 소켓, 소켓 인증 계정, 표로 쌓이는 일반 로그, 줄지 않는 binlog',
               '어려운 실습이에요. 막히면 힌트와 풀이를 보며 따라 해도 완료로 인정돼요. MariaDB 서버를 운영하다 만나는 평범한 사고를, 서버의 실제 설정·계정·로그를 읽고 가장 작은 변경으로 고쳐 봅니다. 서버는 이 컨테이너 안에서 소켓과 루프백으로만 열려 있습니다.',
               'linux-db', '데이터베이스', 20, 90, '🧰',
               [{"title": "옵션 파일(설정 파일)", "url": "https://mariadb.com/kb/en/configuring-mariadb-with-option-files/"}, {"title": "슬로우 쿼리 로그", "url": "https://mariadb.com/kb/en/slow-query-log-overview/"},
                {"title": "unix_socket 인증", "url": "https://mariadb.com/kb/en/authentication-plugin-unix-socket/"}, {"title": "일반 쿼리 로그", "url": "https://mariadb.com/kb/en/general-query-log/"},
                {"title": "PURGE BINARY LOGS", "url": "https://mariadb.com/kb/en/purge-binary-logs/"}, {"title": "skip_name_resolve", "url": "https://mariadb.com/kb/en/server-system-variables/#skip_name_resolve"}], 820)

# ---------------------------------------------------------------- 공통 준비
STOP = "[ -f /run/mysqld/mysqld.pid ] && kill $(cat /run/mysqld/mysqld.pid) 2>/dev/null; for i in $(seq 1 60); do pgrep -x mariadbd >/dev/null || break; sleep 0.5; done"
CFG0 = '/var/tmp/.mycnf820'
LABK = "for f in /srv/lab/*.pid; do [ -f $f ] || continue; p=$(cat $f); kill -- -$p 2>/dev/null || kill $p 2>/dev/null; done"
DROPALL = ("mariadb -N -e \"SELECT CONCAT('DROP USER ', QUOTE(user), '@', QUOTE(host), ';') FROM mysql.user WHERE user NOT IN ('root','mariadb.sys','mysql')\" | mariadb")
BASE_SQL = ("DROP DATABASE IF EXISTS shop; CREATE DATABASE shop; CREATE TABLE shop.orders (id BIGINT PRIMARY KEY, item VARCHAR(20) NOT NULL) ENGINE=InnoDB; "
            "INSERT INTO shop.orders VALUES (1,'pen'),(2,'ink'),(3,'pad');")
RELAY = r"""use strict; use IO::Socket::INET; use IO::Select;
# 다른 서버에서 접속하는 것처럼 보이게 하는 중계: 사용법 tunnel.pl 출발주소 받을포트
$SIG{CHLD} = 'IGNORE';
my ($src, $port) = @ARGV;
my $l = IO::Socket::INET->new(LocalAddr => '127.0.0.1', LocalPort => $port, Listen => 20, ReuseAddr => 1) or die "listen: $!";
while (my $c = $l->accept) {
  my $pid = fork;
  if ($pid) { close $c; next; }
  my $s = IO::Socket::INET->new(PeerAddr => '127.0.0.1', PeerPort => 3306, LocalAddr => $src) or exit 1;
  my $sel = IO::Select->new($c, $s);
  while (my @r = $sel->can_read) {
    for my $f (@r) {
      my $n = sysread($f, my $buf, 65536);
      exit 0 unless $n;
      syswrite(($f == $c ? $s : $c), $buf);
    }
  }
}
"""
def relay(src, port, name):
    return f"(setsid perl /srv/lab/tunnel.pl {src} {port} </dev/null >/dev/null 2>&1 & echo $! > /srv/lab/{name}.pid)"

def prep(sql='', cfgs=(), pre='', up=None, mc='mariadb'):
    """/etc/mysql 과 서버·계정·로그를 처음 상태로 돌린 뒤 cfgs 를 두고 서버를 띄우고 sql 을 넣는다"""
    s = (LABK + "; " + STOP + "; [ -d " + CFG0 + " ] || cp -a /etc/mysql " + CFG0 + "; rm -rf /etc/mysql; cp -a " + CFG0 + " /etc/mysql; "
         "grep -v 'example.com' /etc/hosts > /tmp/.h820; cat /tmp/.h820 > /etc/hosts; rm -f /tmp/.h820; "
         "userdel report >/dev/null 2>&1; rm -rf /srv/lab /srv/db /var/lib/mysql/binlog.* /var/lib/mysql/binlog-* /var/log/mysql/*; mkdir -p /srv/lab; rm -f /root/.my.cnf")
    if pre:
        s += "; " + pre
    for p, t in cfgs:
        s += "; " + put(p, t)
    s += "; " + (up or DBUP)
    s += "; " + mc + " -e \"SET GLOBAL general_log=0\"; " + mc + " -e 'TRUNCATE mysql.general_log; TRUNCATE mysql.slow_log' 2>/dev/null; " + DROPALL.replace('mariadb ', mc + ' ')
    s += "; " + put('/tmp/.s820.sql', BASE_SQL + ' ' + sql) + "; " + mc + " --default-character-set=utf8mb4 < /tmp/.s820.sql; rm -f /tmp/.s820.sql"
    return s

D = '/etc/mysql/mariadb.conf.d/'
RESTART = ("mariadb-admin shutdown\nfor i in $(seq 1 30); do mariadb-admin ping >/dev/null 2>&1 || break; sleep 0.5; done\n"
           "nohup mysqld_safe >/dev/null 2>&1 &\nfor i in $(seq 1 60); do mariadb -e 'select 1' >/dev/null 2>&1 && break; sleep 0.5; done\n")

def pdv(opt):
    """설정 파일에서 서버가 읽는 값 중 마지막 값 (loose- 접두사는 벗겨서 본다)"""
    o = opt.replace('_', '[-_]')
    return "mariadbd --print-defaults 2>/dev/null | tr ' ' '\\n' | grep -E '^--(loose[-_])?" + o + "=' | tail -1 | cut -d= -f2-"

def pdon(opt):
    """플래그 옵션이 설정 파일에서 켜져 있으면 성공(0), 없거나 0/OFF 면 실패(1)"""
    o = opt.replace('_', '[-_]')
    return ("l=$(mariadbd --print-defaults 2>/dev/null | tr ' ' '\\n' | grep -E '^--(loose[-_])?" + o + "(=|$)' | tail -1); "
            "case \"$l\" in '') exit 1;; *=0|*=OFF|*=off|*=false|*=FALSE) exit 1;; esac")

# ---------------------------------------------------------------- 1 조용히 무시되는 설정 파일
T1_CFGS = [(D + '61-errors.cnf', "[mysqld]\n# 접속 오류가 쌓인 호스트를 막는 기준\nmax_connect_errors=500\n"),
           (D + '62-conn.conf', "[mysqld]\n# 접속 폭주에 대비해 최대 접속 수를 올린다\nmax_connections=250\n"),
           (D + '63-cache.cnf', "[mariadbd-10.5]\n# 표 캐시를 4조각으로 나눈다 (이전 서버의 설정을 그대로 옮겨 왔다)\ntable_open_cache_instances=4\n"),
           ]
T1_SETUP = prep('', T1_CFGS)
def t1(var, want):
    return "[ \"$(mariadb -N -e 'SELECT @@global." + var + "')\" = " + str(want) + " ] && [ \"$(" + pdv(var) + ")\" = " + str(want) + " ]"
b.nt('설정 파일 두 개를 추가하고 서버를 재시작했는데 값이 바뀌지 않았다',
     "두 사람이 따로따로 `/etc/mysql/mariadb.conf.d/` 에 설정 파일을 하나씩 추가(`62-conn.*`, `63-cache.cnf`)하고 서버를 재시작했습니다. 서버는 오류 없이 잘 올라왔는데, 두 사람이 의도한 값(각 파일에 적혀 있습니다)이 **적용되지 않았습니다.** "
     "같은 폴더의 `61-errors.cnf` 는 잘 적용되고 있습니다.\n\n"
     "**두 파일의 의도한 값이 모두 적용되게** 고치세요. 값을 바꾸지는 말고, 서버를 다시 시작해도 유지되어야 합니다(서버 시작은 `nohup mysqld_safe >/dev/null 2>&1 &`, 종료는 `mariadb-admin shutdown`). "
     "`61-errors.cnf` 와 서버가 열려 있는 범위(루프백)는 그대로 두세요.",
     '서버가 설정 파일을 읽은 결과(옵션 목록)와 파일에 적힌 내용을 나란히 놓고, 어느 항목이 목록에 빠져 있는지 세어 보세요. 빠진 이유는 파일마다 다릅니다. 읽히는 파일은 이름이 어떻게 끝나는 것뿐인지 → 각 파일 첫 줄의 구역 이름이 이 서버에 맞는지 순서로 하나씩 보세요.',
     "mariadbd --print-defaults | tr ' ' '\\n' | grep -E 'max_conn|table_open'      # 61 의 max_connect_errors 만 나온다\n"
     "ls -l /etc/mysql/mariadb.conf.d/\n"
     "head -n 3 /etc/mysql/mariadb.conf.d/6[23]-*\n"
     "mariadb -e \"SELECT variable_name, global_value, global_value_origin FROM information_schema.system_variables WHERE variable_name IN ('MAX_CONNECTIONS','TABLE_OPEN_CACHE_INSTANCES')\"\n"
     "mv /etc/mysql/mariadb.conf.d/62-conn.conf /etc/mysql/mariadb.conf.d/62-conn.cnf\n"
     "sed -i 's/^\\[mariadbd-10.5\\]/[mysqld]/' /etc/mysql/mariadb.conf.d/63-cache.cnf\n"
     "mariadbd --print-defaults | tr ' ' '\\n' | grep -E 'max_conn|table_open'\n"
     + RESTART +
     "mariadb -N -e 'SELECT @@max_connections, @@table_open_cache_instances'\n\n"
     "# 서버(Ubuntu 의 MariaDB 10.6)는 폴더 안에서 이름이 .cnf 로 끝나는 파일만 읽습니다. 62-conn.conf 는 통째로 건너뜁니다. 63-cache.cnf 의 [mariadbd-10.5] 구역은 10.5 서버만 읽는 구역이라 10.6 서버는 읽지 않습니다. "
     "두 경우 모두 오류 로그에도 경고가 없습니다. "
     "mariadbd --print-defaults 에 나오지 않는 옵션은 서버가 읽지 않는 옵션입니다. table_open_cache_instances 는 읽기 전용 변수라 SET GLOBAL 로는 못 바꾸고 재시작해야 적용됩니다.",
     T1_SETUP,
     [chk('최대 접속 수 설정이 서버에 적용되어 있고 설정 파일에서도 읽힌다', t1('max_connections', 250)),
      chk('표 캐시 분할 설정이 서버에 적용되어 있고 설정 파일에서도 읽힌다', t1('table_open_cache_instances', 4)),
      chk('원래 잘 적용되던 설정과 접속 범위는 그대로다', t1('max_connect_errors', 500) + " && [ \"$(mariadb -N -e 'SELECT @@bind_address')\" = 127.0.0.1 ]")])

# ---------------------------------------------------------------- 2 앱 연결에만 안 남는 슬로우 로그
POOL = ("#!/bin/sh\n# 앱 서버의 연결 풀을 흉내 낸다: 연결 하나를 열어 두고 같은 보고 쿼리를 계속 보낸다. 연결이 끊기면 알아서 다시 연결한다\n"
        "while true; do\n  ( while true; do echo \"SELECT SLEEP(1.6), 'nightly-report' AS job;\"; sleep 2; done ) | mariadb -upool -ppool-Pw8 >/dev/null 2>&1\n  sleep 1\ndone\n")
SL = '/var/log/mysql/slow.log'
T2_SQL = "CREATE USER 'pool'@'localhost' IDENTIFIED BY 'pool-Pw8'; GRANT SELECT ON shop.* TO 'pool'@'localhost';"
T2_SETUP = (prep(T2_SQL, [(D + '60-slow.cnf', "[mysqld]\nslow_query_log=1\nslow_query_log_file=" + SL + "\nlong_query_time=10\n")]) + "; " + put('/srv/lab/pool_app.sh', POOL)
            + "; (setsid sh /srv/lab/pool_app.sh </dev/null >/dev/null 2>&1 & echo $! > /srv/lab/app.pid); sleep 4; "
            + "mariadb -e 'SET GLOBAL long_query_time=1; SET GLOBAL net_read_timeout=61'; " + put(D + '60-slow.cnf', "[mysqld]\nslow_query_log=1\nslow_query_log_file=" + SL + "\nlong_query_time=1\n"))
b.nt('슬로우 로그 기준을 1초로 낮췄는데 앱이 보내는 느린 보고 쿼리만 로그에 남지 않는다',
     "슬로우 쿼리 로그(`/var/log/mysql/slow.log`)는 켜져 있고, 오늘 오전에 기준 시간을 **1초**로 낮췄습니다(서버 값과 설정 파일 모두 1초). 그런데 앱 서버의 보고 작업은 1.6초짜리 쿼리를 계속 보내는데도 이 쿼리가 로그에 **한 번도 남지 않습니다.** "
     "직접 `SELECT SLEEP(2)` 를 실행해 보면 로그에 남습니다. 앱은 `pool` 계정으로 접속해 있고(`sh /srv/lab/pool_app.sh` 로 도는 중), 연결이 끊기면 스스로 다시 연결합니다. 앱 코드와 스크립트는 고칠 수 없습니다.\n\n"
     "**앱이 보내는 느린 쿼리가 슬로우 로그 파일에 남게** 하세요. 서버는 재시작하지 말고, 로그를 켜고 끄는 설정과 기준 시간(1초)은 지금 그대로 두세요.",
     '내가 직접 보낸 쿼리는 남는데 앱의 쿼리는 안 남는다면, 둘의 차이는 연결이 언제 맺어졌느냐일 수 있습니다. 서버 전체 값을 바꿨을 때 이미 열려 있는 연결의 값이 어떻게 되는지 생각하고, 지금 열려 있는 연결 목록에서 앱의 연결을 찾아 보세요.',
     "mariadb -e \"SHOW GLOBAL VARIABLES LIKE 'long_query_time'; SHOW GLOBAL VARIABLES LIKE 'slow_query_log'\"      # 1.000000, ON\n"
     "mariadb -e \"SELECT id, user, time FROM information_schema.processlist WHERE user='pool'\"\n"
     "tail -n 5 /var/log/mysql/slow.log\n"
     "mariadb -e 'KILL USER pool'\n"
     "sleep 7\n"
     "mariadb -e \"SELECT id, user FROM information_schema.processlist WHERE user='pool'\"      # 새 번호의 연결\n"
     "tail -n 8 /var/log/mysql/slow.log\n\n"
     "# SET GLOBAL long_query_time 은 새로 맺는 연결에만 적용됩니다. 연결은 맺을 때 서버 값을 자기 세션 값으로 복사해 가서, 값이 10초일 때 맺어진 앱의 연결은 지금도 10초 기준을 씁니다. "
     "내가 새로 접속해 보낸 SLEEP(2) 는 1초 기준이라 남아서 로그가 정상으로 보였던 것입니다. 앱 연결을 끊으면(KILL USER pool) 앱이 다시 연결하면서 새 기준(1초)을 받습니다. 서버를 재시작해도 같은 효과지만 서비스 전체가 끊깁니다.",
     T2_SETUP,
     [chk('앱의 현재 연결이 보낸 느린 쿼리가 슬로우 로그 파일에 남는다',
          "id=$(mariadb -N -e \"SELECT MAX(id) FROM information_schema.processlist WHERE user='pool'\"); [ -n \"$id\" ] && [ \"$id\" != NULL ] || exit 1; "
          "for i in $(seq 1 18); do grep -A8 \"^# Thread_id: $id \" " + SL + " | grep -A7 'Query_time: 1[.][5-9]' | grep -q 'nightly-report' && exit 0; sleep 0.5; done; exit 1"),
      chk('슬로우 로그는 켜져 있고 기준은 1초다 (서버와 설정 파일 모두)',
          "[ \"$(mariadb -N -e 'SELECT @@global.slow_query_log, @@global.long_query_time' | tr '\\t' ' ')\" = '1 1.000000' ] && [ \"$(" + pdv('long_query_time') + ")\" = 1 ] && [ \"$(mariadb -N -e 'SELECT @@global.slow_query_log_file')\" = " + SL + " ]"),
      chk('서버는 재시작되지 않았다 (운영 중인 서버다)', "[ \"$(mariadb -N -e 'SELECT @@global.net_read_timeout')\" = 61 ]")])

# ---------------------------------------------------------------- 3 이름 없는 계정이 가린 로그인
WEBJ = "#!/bin/sh\n# 앱 서버가 접속하는 방식 (중계 3391 을 거쳐 다른 서버에서 오는 것처럼)\nmariadb -uapp -pAppPw7 -h127.0.0.1 -P3391 shop -e \"INSERT INTO orders VALUES (UUID_SHORT(),'web'); SELECT 'saved' AS result\"\n"
LOCJ = "#!/bin/sh\n# 이 DB 서버 안에서 도는 야간 적재 (같은 서버의 소켓으로 접속)\nmariadb -uapp -pAppPw7 shop -e \"INSERT INTO orders VALUES (UUID_SHORT(),'night'); SELECT 'saved' AS result\"\n"
T3_SQL = ("CREATE USER 'app'@'%' IDENTIFIED BY 'AppPw7'; GRANT SELECT, INSERT ON shop.* TO 'app'@'%'; "
          "CREATE USER 'reader'@'localhost' IDENTIFIED BY 'ReadPw4'; GRANT SELECT ON shop.* TO 'reader'@'localhost'; "
          "CREATE USER ''@'localhost';")
T3_SETUP = (prep(T3_SQL) + "; " + put('/srv/lab/tunnel.pl', RELAY) + "; " + relay('127.0.0.2', 3391, 't1') + "; sleep 1; " + put('/srv/lab/web_job.sh', WEBJ) + "; " + put('/srv/lab/nightly_load.sh', LOCJ))
T3_GR = ("g=$(%s shop -N -e 'SHOW GRANTS' 2>/dev/null | grep -v '^GRANT USAGE ON \\*\\.\\*' | sed 's/ TO .*//' | sort -u); [ \"$g\" = 'GRANT SELECT, INSERT ON `shop`.*' ] || exit 1; "
         "if %s -e 'CREATE TABLE shop.zz820 (a INT)' >/dev/null 2>&1; then mariadb -e 'DROP TABLE shop.zz820'; exit 1; fi; ")
AL = "mariadb -uapp -pAppPw7"
AR = "mariadb -uapp -pAppPw7 -h127.0.0.1 -P3391"
b.nt('이 서버 안에서 도는 야간 적재만 ERROR 1045 로 거부된다: 같은 app 계정에 같은 비밀번호인데 앱 서버는 잘 접속한다',
     "쇼핑몰 앱 서버는 `app` 계정으로 DB 에 접속해 주문을 잘 저장합니다(`sh /srv/lab/web_job.sh` 는 다른 서버에서 오는 앱의 접속을 흉내 냅니다). 그런데 이 DB 서버 안에서 도는 야간 적재 `sh /srv/lab/nightly_load.sh` 는 "
     "**같은 `app` 계정에 같은 비밀번호인데도** `ERROR 1045 (28000): Access denied` 로 거부됩니다. 이 서버의 조회 전용 계정 `reader` 는 안에서도 접속이 잘 됩니다.\n\n"
     "두 스크립트를 실행해 오류를 읽고, **`app` 이 서버 안에서도 밖에서도 접속되게** 고치세요. 어느 쪽으로 접속하든 `app` 의 권한은 `shop` 의 조회·추가뿐이어야 하고(권한을 넓히지 마세요), 앱 서버의 접속은 계속 되어야 합니다. `reader` 와 스크립트 파일은 건드리지 마세요. 이 서버에는 이름 없이 접속해야 하는 곳이 없습니다.",
     '접속할 때 말한 계정 이름과 서버가 실제로 인정한 계정이 다를 수 있습니다. 두 가지를 각각 보여 주는 함수가 있습니다. 계정 목록을 처음부터 끝까지 훑어서 평소와 모양이 다른 행이 없는지, 그 행이 어느 위치에서 오는 접속을 먼저 받는지 생각해 보세요.',
     "sh /srv/lab/web_job.sh          # result, saved\n"
     "sh /srv/lab/nightly_load.sh     # ERROR 1045 (28000): Access denied for user 'app'@'localhost' (using password: YES)\n"
     "mariadb -e \"SELECT user, host FROM mysql.user ORDER BY user, host\"       # user 가 비어 있는 행이 있다\n"
     "mariadb -uapp -e 'SELECT USER(), CURRENT_USER()'       # app@localhost 와 @localhost\n"
     "mariadb -e \"DROP USER ''@'localhost'\"\n"
     "sh /srv/lab/nightly_load.sh     # result, saved\n"
     "sh /srv/lab/web_job.sh          # saved\n\n"
     "# 이름이 빈 계정(''@'localhost', 익명 계정)은 어떤 이름으로 접속해도 이름 칸이 맞는 계정으로 취급됩니다. 서버는 접속자의 위치에 가장 구체적으로 맞는 행을 먼저 고르므로, 서버 안(localhost)에서 오는 접속은 'app'@'%' 보다 ''@'localhost' 가 앞섭니다. "
     "그 계정은 비밀번호가 없어서, 비밀번호를 말하며 들어온 app 은 인증에서 거부됩니다(비밀번호를 빼고 접속하면 오히려 익명 계정으로 들어가져 USER() 는 app@localhost, CURRENT_USER() 는 @localhost 로 다르게 나옵니다). "
     "다른 서버에서 오는 접속(127.0.0.2)은 localhost 가 아니라서 ''@'localhost' 에 맞지 않고 'app'@'%' 로 들어갑니다. reader 는 'reader'@'localhost' 가 따로 있어서 가려지지 않습니다. "
     "고치는 방법은 익명 계정을 지우는 것이 가장 작고 안전합니다(app 만 따로 만들어 접속을 되게 해도 이름 없는 계정이 남아 보안상 위험하므로, 이 과제는 이름 없는 계정이 없어야 통과합니다).",
     T3_SETUP,
     [chk('서버 안(소켓)에서 app 계정으로 접속해 주문을 저장할 수 있다',
          "t=$(date +%s%N); " + AL + " shop -e \"INSERT INTO orders VALUES ($t,'chk')\" >/dev/null 2>&1; r=$?; mariadb shop -e \"DELETE FROM orders WHERE id=$t\"; exit $r"),
      chk('다른 서버(중계)에서 접속하는 앱의 저장도 계속 된다',
          "t=$(date +%s%N); " + AR + " shop -e \"INSERT INTO orders VALUES ($t,'chk')\" >/dev/null 2>&1; r=$?; mariadb shop -e \"DELETE FROM orders WHERE id=$t\"; exit $r"),
      chk('어느 쪽으로 접속하든 app 의 권한은 shop 의 조회·추가뿐이다', (T3_GR % (AL, AL)) + (T3_GR % (AR, AR)) + "exit 0"),
      chk('이름 없이 접속되는 계정이 남아 있지 않다', "[ \"$(mariadb -N -e \"SELECT COUNT(*) FROM mysql.user WHERE user=''\")\" = 0 ]"),
      chk('reader 계정은 그대로다', "[ \"$(mariadb -N -e \"SELECT COUNT(*) FROM mysql.user WHERE user='reader' AND host='localhost'\")\" = 1 ] && mariadb -ureader -pReadPw4 shop -N -e 'SELECT COUNT(*) FROM orders' >/dev/null 2>&1")])

# ---------------------------------------------------------------- 4 이름 조회를 끈 뒤 호스트 이름 계정
BATCH = "#!/bin/sh\n# 배치 서버(batch1.example.com)의 일일 집계 (중계 3391 로 배치 서버에서 오는 것처럼)\nmariadb -uapp -pBatchPw3 -h127.0.0.1 -P3391 shop -N -e 'SELECT COUNT(*) FROM orders'\n"
T4_SQL = ("CREATE USER 'app'@'batch1.example.com' IDENTIFIED BY 'BatchPw3'; GRANT SELECT ON shop.* TO 'app'@'batch1.example.com'; "
          "CREATE USER 'web'@'127.0.0.3' IDENTIFIED BY 'WebPw5'; GRANT SELECT, INSERT ON shop.* TO 'web'@'127.0.0.3';")
T4_SETUP = (prep(T4_SQL, [(D + '60-perf.cnf', "[mysqld]\n# 접속할 때 DNS 로 호스트 이름을 찾느라 느려져서 이번 주에 끈다\nskip_name_resolve=1\n")],
                 pre="echo '127.0.0.2 batch1.example.com' >> /etc/hosts; echo '127.0.0.3 web1.example.com' >> /etc/hosts")
            + "; " + put('/srv/lab/tunnel.pl', RELAY) + "; " + relay('127.0.0.2', 3391, 't1') + "; " + relay('127.0.0.3', 3392, 't2') + "; sleep 1; " + put('/srv/lab/batch_pull.sh', BATCH))
T4_BA = "mariadb -uapp -pBatchPw3 -h127.0.0.1 -P3391"
b.nt('접속 지연을 줄이려고 DNS 조회를 끈 뒤로 배치 서버의 집계가 ERROR 1130 으로 거부된다',
     "이번 주에 접속이 느려지는 문제를 잡으려고 서버 설정 `60-perf.cnf` 에 이름 조회를 끄는 옵션(`skip_name_resolve`)을 넣었고, 이 설정은 **계속 켜 두기로** 했습니다. 그 뒤로 배치 서버(`batch1.example.com`)가 매일 돌리는 집계 `sh /srv/lab/batch_pull.sh` 가 "
     "`ERROR 1130 (HY000)` 로 거부됩니다. 계정은 그대로 있습니다. 웹 서버의 `web` 계정은 아무 문제 없이 접속됩니다.\n\n"
     "오류를 읽고 **배치 서버의 `app` 접속이 다시 되게** 고치세요. `app` 의 권한(`shop` 조회)과 비밀번호는 그대로이고, **배치 서버가 아닌 다른 주소**(웹 서버 쪽 중계 포트 3392 에서 오는 접속)에서는 `app` 이 접속되면 안 됩니다. 이름 조회를 끈 설정은 되돌리지 마세요.",
     '오류 메시지에 서버가 본 접속자의 주소가 어떤 모양으로 나오는지 읽어 보세요. 이름 조회를 끈 서버가 계정의 host 칸을 어떻게 비교하는지, 그리고 잘 되는 web 계정의 host 칸은 어떤 모양인지 계정 목록에서 비교해 보세요.',
     "sh /srv/lab/batch_pull.sh       # ERROR 1130 (HY000): Host '127.0.0.2' is not allowed to connect to this MariaDB server\n"
     "mariadb -e \"SELECT user, host FROM mysql.user WHERE user IN ('app','web')\"      # web 은 IP, app 은 호스트 이름\n"
     "mariadb -e \"SELECT @@skip_name_resolve\"\n"
     "mariadb -e \"RENAME USER 'app'@'batch1.example.com' TO 'app'@'127.0.0.2'\"\n"
     "sh /srv/lab/batch_pull.sh       # 3\n\n"
     "# skip_name_resolve 를 켜면 서버는 접속자의 IP 를 이름으로 바꾸지 않아서, host 칸에 호스트 이름(batch1.example.com)을 쓴 계정에는 어떤 접속도 맞지 않습니다. 이런 계정은 오류 없이 그냥 쓸 수 없게 됩니다(예외는 localhost). "
     "오류 메시지가 보여 주는 IP 로 host 칸을 바꾸면(RENAME USER 는 비밀번호와 권한을 그대로 옮깁니다) 됩니다. 127.0.0.% 나 % 처럼 넓은 패턴을 쓰면 웹 서버 주소(127.0.0.3)에서도 app 이 접속되어 버립니다. "
     "설정을 되돌려 이름 조회를 다시 켜면 접속은 되지만, 이 서버에서 접속이 느려지던 문제가 돌아옵니다.",
     T4_SETUP,
     [chk('배치 서버 쪽(중계 3391)에서 app 으로 접속해 shop 을 조회할 수 있다', T4_BA + " shop -N -e 'SELECT COUNT(*) FROM orders' >/dev/null 2>&1"),
      chk('다른 주소(중계 3392)에서는 app 계정이 접속되지 않는다', "if mariadb -uapp -pBatchPw3 -h127.0.0.1 -P3392 -e 'SELECT 1' >/dev/null 2>&1; then exit 1; fi; exit 0"),
      chk('app 의 권한은 shop 조회뿐이고 비밀번호는 그대로다',
          "g=$(" + T4_BA + " shop -N -e 'SHOW GRANTS' 2>/dev/null | grep -v '^GRANT USAGE ON \\*\\.\\*' | sed 's/ TO .*//' | sort -u); [ \"$g\" = 'GRANT SELECT ON `shop`.*' ] || exit 1; "
          "if " + T4_BA + " -e 'CREATE TABLE shop.zz820 (a INT)' >/dev/null 2>&1; then mariadb -e 'DROP TABLE shop.zz820'; exit 1; fi; exit 0"),
      chk('이름 조회를 끈 설정은 그대로 켜져 있다', "[ \"$(mariadb -N -e 'SELECT @@global.skip_name_resolve')\" = 1 ] && ( " + pdon('skip_name_resolve') + " )"),
      chk('웹 서버의 web 계정은 그대로 쓸 수 있다', "mariadb -uweb -pWebPw5 -h127.0.0.1 -P3392 shop -N -e 'SELECT COUNT(*) FROM orders' >/dev/null 2>&1")])

# ---------------------------------------------------------------- 5 어긋난 소켓
DUMP = "#!/bin/sh\n# 매일 밤 shop 을 덤프한다 (다른 서버에서도 같은 파일을 쓴다)\nmkdir -p /srv/lab/out\nmariadb-dump shop > /srv/lab/out/shop.sql\n"
DUMP_MD5 = hashlib.md5(DUMP.encode()).hexdigest()
SOCK = '/srv/db/mysql.sock'
UP5 = "(nohup mysqld_safe >/dev/null 2>&1 &); for i in $(seq 1 60); do mariadb -S " + SOCK + " -e 'select 1' >/dev/null 2>&1 && break; sleep 0.5; done"
T5_SETUP = (prep('', [(D + '70-socket.cnf', "[mysqld]\n# 소켓을 데이터 디스크 쪽으로 옮겼다\nsocket=" + SOCK + "\n")], pre="mkdir -p /srv/db /run/mysqld; chown mysql:mysql /srv/db /run/mysqld", up=UP5, mc="mariadb -S " + SOCK)
            + "; " + put('/srv/lab/dump_shop.sh', DUMP))
b.nt('서버는 분명 떠 있는데 mariadb 로 접속하면 ERROR 2002 가 난다',
     "어제 DB 설정을 정리한 뒤로 DB 서버에서 `mariadb` 명령이 `ERROR 2002 (HY000): Can't connect to local server through socket` 로 접속하지 못합니다. 그런데 `ps` 로 보면 서버(`mariadbd`)는 떠 있고 앱도 정상입니다. "
     "야간 백업 `sh /srv/lab/dump_shop.sh`(`mariadb-dump shop` 을 실행)도 같은 오류로 실패합니다. 이 스크립트는 다른 서버에서도 같은 파일을 쓰므로 **고치지 마세요.**\n\n"
     "원인을 찾아 **옵션을 주지 않은 `mariadb` 와 백업 스크립트가 다시 동작하게** 하세요. 서버가 어디에서 소켓을 여는지 먼저 알아내야 합니다. 서버의 데이터는 그대로이고, TCP 접속 범위는 건드리지 마세요. "
     "(서버를 다시 띄우려면 `nohup mysqld_safe >/dev/null 2>&1 &`)",
     '클라이언트는 설정 파일에서 소켓 경로를 읽고, 서버는 자기 설정에서 소켓 경로를 읽습니다. 두 값이 같은지 확인하려면 서버가 지금 실제로 연 소켓과, 클라이언트가 가려는 경로를 각각 찾아야 합니다. 소켓 파일은 열려 있는 소켓 목록이나 서버 프로세스의 실행 옵션에서 보입니다.',
     "mariadb -e 'select 1'            # ERROR 2002 ... socket '/run/mysqld/mysqld.sock'\n"
     "ss -xl | grep -i sock            # /srv/db/mysql.sock 을 서버가 열고 있다\n"
     "grep -rn socket /etc/mysql/ | grep -v '^.*:#'\n"
     "printf '[client]\\nsocket=/srv/db/mysql.sock\\n' > /etc/mysql/mariadb.conf.d/80-client-socket.cnf\n"
     "mariadb -e 'select @@socket'     # /srv/db/mysql.sock\n"
     "sh /srv/lab/dump_shop.sh && ls -l /srv/lab/out\n\n"
     "# 서버는 [mysqld] 의 socket 줄을 따라 /srv/db/mysql.sock 으로 소켓을 열었고, mariadb·mariadb-dump 같은 클라이언트는 [client-server] 구역(/etc/mysql/mariadb.cnf)의 기본값 /run/mysqld/mysqld.sock 으로 접속하려다 실패합니다. "
     "서버가 정상이어도 클라이언트가 보는 소켓 경로와 서버가 연 경로가 다르면 ERROR 2002 가 납니다. 고치는 길은 두 가지입니다. 클라이언트 쪽에 [client] socket 줄을 추가하면 서버를 재시작하지 않아도 됩니다. "
     "또는 서버 쪽 socket 줄을 지우고 서버를 재시작해 기본 경로로 돌아가도 됩니다. 소켓 파일에 심볼릭 링크를 걸면 당장은 되지만 설정과 실제가 어긋난 채로 남아, 다음 재시작 때 다시 문제가 됩니다.",
     T5_SETUP,
     [chk('옵션 없이 mariadb 로 서버에 접속할 수 있다', "mariadb -N -e 'SELECT COUNT(*) FROM shop.orders' >/dev/null 2>&1"),
      chk('야간 백업 스크립트가 shop 을 덤프한다',
          "rm -rf /srv/lab/out; timeout 12 sh /srv/lab/dump_shop.sh >/dev/null 2>&1; r=1; grep -q 'INSERT INTO `orders`' /srv/lab/out/shop.sql 2>/dev/null && r=0; rm -rf /srv/lab/out; exit $r"),
      chk('클라이언트의 설정이 서버가 실제로 연 소켓과 같은 경로를 가리킨다',
          "s=$(mariadb --print-defaults 2>/dev/null | tr ' ' '\\n' | grep '^--socket=' | tail -1 | cut -d= -f2-); [ -n \"$s\" ] && [ \"$s\" = \"$(mariadb -N -e 'SELECT @@socket')\" ] && [ ! -L \"$s\" ] && [ ! -L /run/mysqld/mysqld.sock ]"),
      chk('스크립트와 서버의 데이터·TCP 범위는 그대로다',
          "[ \"$(md5sum < /srv/lab/dump_shop.sh | cut -d' ' -f1)\" = " + DUMP_MD5 + " ] && [ \"$(mariadb -N -e 'SELECT COUNT(*) FROM shop.orders')\" = 3 ] && [ \"$(mariadb -N -e 'SELECT @@bind_address')\" = 127.0.0.1 ]")])

# ---------------------------------------------------------------- 6 소켓 인증 계정에 비밀번호로 접속
BIQ = "#!/bin/sh\n# BI 도구가 접속하는 방식 (TCP, 비밀번호)\nmariadb -ureport -pBiPw42 -h127.0.0.1 shop -N -e 'SELECT COUNT(*) FROM orders'\n"
CRON = "#!/bin/sh\n# 서버 OS 계정 report 로 도는 야간 보고 (소켓, 비밀번호 없음)\nsu -s /bin/sh report -c \"mariadb shop -N -e 'SELECT COUNT(*) FROM orders'\"\n"
T6_SQL = "CREATE USER 'report'@'localhost' IDENTIFIED VIA unix_socket; GRANT SELECT ON shop.* TO 'report'@'localhost';"
T6_SETUP = (prep(T6_SQL, pre="true") + "; useradd -M -d /nonexistent -s /bin/sh report >/dev/null 2>&1; " + put('/srv/lab/bi_query.sh', BIQ) + "; " + put('/srv/lab/cron_report.sh', CRON))
RPT = "mariadb -ureport -pBiPw42 -h127.0.0.1"
b.nt('BI 도구가 report 계정으로 접속하면 ERROR 1698 로 거부된다: 같은 계정으로 서버 OS 계정의 야간 보고는 잘 돈다',
     "서버의 `report` 계정은 OS 계정 `report` 가 도는 야간 보고(`sh /srv/lab/cron_report.sh`)에서 잘 쓰이고 있습니다. 이번에 BI 도구도 같은 `report` 계정으로 **비밀번호 `BiPw42`** 로 접속하도록 했는데 "
     "`sh /srv/lab/bi_query.sh` 가 `ERROR 1698 (28000): Access denied for user 'report'@'localhost'` 로 거부됩니다. 비밀번호는 맞게 넣었고, 계정에 `shop` 조회 권한도 있습니다.\n\n"
     "**BI 도구(TCP, 비밀번호)와 야간 보고(OS 계정으로 소켓 접속) 둘 다 되게** 고치세요. 새 계정을 만들지 말고 `report` 계정을 고치되, 권한은 지금(`shop` 조회)보다 넓히지 마세요. "
     "비밀번호 없이 들어올 수 있는 길이 새로 생기거나, OS 계정 `root` 가 `report` 로 들어올 수 있게 되면 안 됩니다.",
     '계정은 이름과 host 말고도 어떤 방식으로 신원을 증명하는지(인증 방식)가 정해져 있습니다. 이 계정이 어떤 방식인지 확인하는 방법이 두 가지(생성문을 보는 명령, mysql 의 계정 표) 있습니다. 한 계정에 인증 방식을 둘 이상 줄 수 있는지도 살펴보세요.',
     "sh /srv/lab/bi_query.sh        # ERROR 1698 (28000): Access denied for user 'report'@'localhost'\n"
     "sh /srv/lab/cron_report.sh     # 3\n"
     "mariadb -e \"SHOW CREATE USER 'report'@'localhost'\"       # IDENTIFIED VIA unix_socket\n"
     "mariadb -e \"ALTER USER 'report'@'localhost' IDENTIFIED VIA unix_socket OR mysql_native_password USING PASSWORD('BiPw42')\"\n"
     "mariadb -e \"SHOW CREATE USER 'report'@'localhost'\"\n"
     "sh /srv/lab/bi_query.sh        # 3\n"
     "sh /srv/lab/cron_report.sh     # 3\n\n"
     "# 이 계정은 인증 방식이 unix_socket 하나뿐이라, 소켓으로 접속하는 OS 사용자 이름이 계정 이름과 같을 때만 통과합니다(root 가 -ureport 를 써도 거부). 비밀번호를 말하며 TCP 로 들어오는 BI 도구에는 비밀번호 방식이 없어서 1698 로 거부됩니다. "
     "IDENTIFIED BY '...' 로 바꾸면 BI 는 되지만 unix_socket 이 사라져 야간 보고가 끊깁니다. 'IDENTIFIED VIA unix_socket OR mysql_native_password USING PASSWORD(...)' 처럼 OR 로 묶으면 둘 중 하나만 통과해도 로그인됩니다. "
     "비밀번호를 주지 않고 접속하면 unix_socket 은 OS 사용자 이름이 맞을 때만 통과하므로 root 가 -ureport 로 들어올 수 없습니다.",
     T6_SETUP,
     [chk('BI 도구 방식(TCP, 비밀번호)으로 접속해 shop 을 조회할 수 있다', RPT + " shop -N -e 'SELECT COUNT(*) FROM orders' >/dev/null 2>&1"),
      chk('OS 계정 report 로 소켓 접속하는 야간 보고도 계속 된다', "[ \"$(timeout 10 sh /srv/lab/cron_report.sh 2>/dev/null)\" = 3 ]"),
      chk('틀린 비밀번호나 비밀번호 없이, 다른 OS 계정(root)으로는 접속되지 않는다',
          "if mariadb -ureport -pWrongPw1 -h127.0.0.1 -e 'SELECT 1' >/dev/null 2>&1; then exit 1; fi; if mariadb -ureport -h127.0.0.1 -e 'SELECT 1' >/dev/null 2>&1; then exit 1; fi; "
          "if mariadb -ureport shop -e 'SELECT 1' >/dev/null 2>&1; then exit 1; fi; exit 0"),
      chk('report 의 권한은 shop 조회뿐이고 report 계정은 하나뿐이다',
          "g=$(" + RPT + " shop -N -e 'SHOW GRANTS' 2>/dev/null | grep -v '^GRANT USAGE ON \\*\\.\\*' | sed 's/ TO .*//' | sort -u); [ \"$g\" = 'GRANT SELECT ON `shop`.*' ] || exit 1; "
          "if " + RPT + " -e 'CREATE TABLE shop.zz820 (a INT)' >/dev/null 2>&1; then mariadb -e 'DROP TABLE shop.zz820'; exit 1; fi; "
          "[ \"$(mariadb -N -e \"SELECT COUNT(*) FROM mysql.user WHERE user='report'\")\" = 1 ]")])

# ---------------------------------------------------------------- 7 표로 쌓이는 일반 로그
GL = '/var/lib/mysql/mysql/general_log.CSV'
T7_SETUP = (prep('', [(D + '60-logs.cnf', "[mysqld]\n# 슬로우 로그는 표에 쌓아 두고 쓴다\nslow_query_log=1\nlong_query_time=2\nlog_output=TABLE\n# 지난달 장애 조사 때 켰다\ngeneral_log=1\n")])
            + "; mariadb -e 'SET GLOBAL general_log=1; SET GLOBAL net_read_timeout=61'; perl -e 'for (1..170) { print \"SELECT \\\"\" . (\"x\" x 70000) . \"\\\";\\n\" }' | mariadb >/dev/null; sleep 1")
b.nt('데이터 폴더가 계속 커져 디스크 경보가 났다: 일반 로그 파일은 어디에도 없는데 공간은 줄지 않는다',
     "DB 서버의 데이터 폴더(`/var/lib/mysql`)가 며칠째 커져서 디스크 사용률 경보가 났습니다. 데이터베이스 크기는 그대로인데 폴더만 커집니다. 서버의 로그 파일(`/var/log/mysql`)은 작습니다.\n\n"
     "**공간을 늘리는 것이 무엇인지 찾아** 더 커지지 않게 하고 **이미 커진 만큼의 공간도 돌려받으세요.** 서버는 재시작하지 말고, 설정은 서버를 다시 시작해도 같은 상태여야 합니다. "
     "슬로우 쿼리 로그(기준 2초, 서버의 표에 쌓아 두는 방식)는 팀이 쓰고 있으니 **지금처럼 계속 쌓여야** 합니다.",
     '`mysql` 데이터베이스 폴더(`/var/lib/mysql/mysql`)를 크기 순으로 정렬해 보면(`ls -lS`) 데이터 파일이 아닌 것이 맨 위에 있을 수 있습니다. 로그를 파일이 아니라 다른 형태로 쌓는 설정이 있는지, 그 로그를 끄는 것과 이미 쌓인 것을 비우는 것이 따로따로인지 생각해 보세요.',
     "ls -lS /var/lib/mysql/mysql | head -n 4              # general_log.CSV 가 맨 위에 있다\n"
     "mariadb -e \"SELECT @@general_log, @@log_output\"      # 1, TABLE\n"
     "mariadb -e 'SET GLOBAL general_log=0'\n"
     "mariadb -e 'TRUNCATE TABLE mysql.general_log'\n"
     "sed -i '/^general_log/d' /etc/mysql/mariadb.conf.d/60-logs.cnf\n"
     "cat /etc/mysql/mariadb.conf.d/60-logs.cnf\n"
     "ls -l /var/lib/mysql/mysql/general_log.CSV\n\n"
     "# 일반 쿼리 로그(general_log)가 켜져 있고 출력이 표(log_output=TABLE)라서, 서버가 받은 모든 문장이 mysql.general_log 표(CSV 파일)에 쌓이고 있었습니다. 로그 파일이 아니어서 /var/log 에서는 보이지 않습니다. "
     "끄는 것(SET GLOBAL general_log=0)과 쌓인 것을 비우는 것(TRUNCATE)은 따로입니다. 표를 비우는 것은 DELETE 가 아니라 TRUNCATE 입니다(DELETE 는 로그가 켜져 있든 꺼져 있든 ERROR 1556 You can't use locks with log tables). 끈 뒤 TRUNCATE 하면 파일이 0바이트로 돌아옵니다. "
     "설정 파일에서는 general_log 줄만 지우고 슬로우 로그 줄과 log_output 은 그대로 둡니다(log_output 은 두 로그가 함께 쓰는 값이라 바꾸면 슬로우 로그가 표에서 파일로 옮겨 갑니다).",
     T7_SETUP,
     [chk('일반 로그가 꺼져 있고 서버를 다시 시작해도 켜지지 않는다', "[ \"$(mariadb -N -e 'SELECT @@global.general_log')\" = 0 ] && ! ( " + pdon('general_log') + " )"),
      chk('쌓였던 일반 로그가 비워져 데이터 폴더의 공간이 돌아왔다',
          "[ -f " + GL + " ] && [ \"$(stat -c %s " + GL + ")\" -lt 1000000 ] && mariadb -N -e 'SELECT COUNT(*) FROM mysql.general_log' >/dev/null 2>&1"),
      chk('슬로우 쿼리 로그는 지금처럼 표에 쌓이는 설정이 그대로다',
          "[ \"$(mariadb -N -e 'SELECT @@global.slow_query_log, @@global.long_query_time, @@global.log_output' | tr '\\t' ' ')\" = '1 2.000000 TABLE' ] && ( " + pdon('slow_query_log') + " ) && [ \"$(" + pdv('long_query_time') + ")\" = 2 ] && [ \"$(" + pdv('log_output') + ")\" = TABLE ]"),
      chk('서버는 재시작되지 않았다 (운영 중인 서버다)', "[ \"$(mariadb -N -e 'SELECT @@global.net_read_timeout')\" = 61 ]")])

# ---------------------------------------------------------------- 8 줄지 않는 binlog
BL = '/var/lib/mysql/binlog'
T8_SETUP = (prep('', [(D + '60-binlog.cnf', "[mysqld]\nlog_bin=" + BL + "\nserver_id=1\n")])
            + "; for i in 1 2 3 4 5 6 7; do mariadb -e 'FLUSH BINARY LOGS'; done; "
            + "touch -d '9 days ago' " + BL + ".000001 " + BL + ".000002; touch -d '5 days ago' " + BL + ".000003 " + BL + ".000004; touch -d '48 hours ago' " + BL + ".000005 " + BL + ".000006; touch -d '30 hours ago' " + BL + ".000007; "
            + "mariadb -e 'SET GLOBAL binlog_expire_logs_seconds=259200; SET GLOBAL net_read_timeout=61'; sleep 1")
T8_SEC = ("l=$(mariadbd --print-defaults 2>/dev/null | tr ' ' '\\n' | grep -E '^--(expire[-_]logs[-_]days|binlog[-_]expire[-_]logs[-_]seconds)=' | tail -1); "
          "n=${l%%=*}; v=${l#*=}; case \"$n\" in *days) s=$(echo \"$v\" | awk '{printf \"%d\", $1*86400}');; *) s=$v;; esac; [ \"$s\" = 259200 ]")
T8_LIST = "mariadb -N -e 'SHOW BINARY LOGS' | cut -f1 | sort"
b.nt('보관 기간을 3일로 줄였다는데 일주일 넘은 바이너리 로그가 그대로 남아 있다',
     "DB 서버 디스크 사용률이 높아 바이너리 로그(binlog)를 살폈습니다. 지난주에 누군가 서버를 켜 둔 채로 보관 기간을 **3일**(259200초)로 줄였다고 하는데, 일주일 넘은 로그가 그대로 있습니다(파일은 `/var/lib/mysql/binlog.0*`). "
     "이 서버의 binlog 는 하루 한 번 증분 백업이 읽어 가므로 **3일 안의 로그는 모두 남아야** 합니다.\n\n"
     "**3일보다 오래된 로그를 서버가 아는 방식으로 정리하고**(파일을 직접 `rm` 하지 않습니다), **앞으로도 보관 기간이 3일이 되도록** 고치세요. 서버를 다시 시작해도 3일이어야 하고, 지금 서버를 재시작하지는 마세요. "
     "(`SHOW BINARY LOGS` 는 크기만 보여 주므로 파일의 날짜는 `ls -l` 로 봅니다.)",
     '지금 서버가 알고 있는 보관 기간과, 서버를 다시 시작했을 때 설정 파일에서 읽을 보관 기간이 같은지 따로 확인해 보세요. 그리고 보관 기간이 바뀌었을 때 서버가 오래된 로그를 정확히 언제 지우는지 생각해 보세요. 지금 바로 정리하려면 `FLUSH BINARY LOGS` 나 `PURGE BINARY LOGS` 계열 명령을 `help` 로 살펴보세요.',
     "ls -l --time-style=long-iso /var/lib/mysql/binlog.0*\n"
     "mariadb -N -e 'SELECT @@binlog_expire_logs_seconds'      # 259200\n"
     "mariadbd --print-defaults | tr ' ' '\\n' | grep expire    # --expire_logs_days=10 (50-server.cnf)\n"
     "printf '[mysqld]\\nbinlog_expire_logs_seconds=259200\\n' > /etc/mysql/mariadb.conf.d/90-binlog-retention.cnf\n"
     "mariadbd --print-defaults | tr ' ' '\\n' | grep expire    # 10일 줄 다음에 259200 이 나온다 (나중 값이 이긴다)\n"
     "mariadb -e 'FLUSH BINARY LOGS'\n"
     "mariadb -e 'SHOW BINARY LOGS'\n"
     "ls -l --time-style=long-iso /var/lib/mysql/binlog.0*\n\n"
     "# 지금 서버의 보관 기간은 3일이지만 설정 파일(50-server.cnf)의 expire_logs_days=10 이 그대로라서 재시작하면 10일로 돌아갑니다. 새 설정은 /etc/mysql/mariadb.conf.d/ 에 이름이 나중인 파일(90-)로 두어 이기게 합니다. "
     "또 보관 기간이 지난 로그는 설정을 바꾼 순간 지워지지 않고, 서버가 binlog 를 새 파일로 넘길 때(FLUSH BINARY LOGS 나 파일 크기 한도 도달)와 서버를 시작할 때 지워집니다. 그래서 하루에 한 번도 안 넘어가는 서버에서는 오래된 파일이 그대로 남아 있었습니다. "
     "FLUSH BINARY LOGS 로 새 파일로 넘기면 수정 시각이 3일보다 오래된 파일(1~4번)만 서버가 목록과 함께 지웁니다. PURGE BINARY LOGS BEFORE 로 날짜를 지정해 지워도 됩니다. "
     "RESET MASTER 는 3일 안의 로그까지 모두 지우므로 쓰면 안 되고, 파일을 rm 으로 지우면 서버의 목록(index)과 어긋납니다.",
     T8_SETUP,
     [chk('3일보다 오래된 binlog 가 디스크와 서버 목록에서 모두 사라졌다',
          "for n in 1 2 3 4; do [ ! -e " + BL + ".00000$n ] || exit 1; mariadb -N -e 'SHOW BINARY LOGS' | cut -f1 | grep -q \"^binlog.00000$n$\" && exit 1; done; exit 0"),
      chk('3일 안의 binlog 는 모두 그대로 남아 있다',
          "for n in 5 6 7; do [ -e " + BL + ".00000$n ] || exit 1; mariadb -N -e 'SHOW BINARY LOGS' | cut -f1 | grep -q \"^binlog.00000$n$\" || exit 1; done; exit 0"),
      chk('서버의 binlog 목록과 디스크의 binlog 파일이 일치한다',
          "d=$(ls /var/lib/mysql | grep -E '^binlog[.][0-9]+$' | sort); [ -n \"$d\" ] && [ \"$d\" = \"$(" + T8_LIST + ")\" ]"),
      chk('보관 기간이 서버 값과 설정 파일(재시작 뒤) 모두 3일이다', "[ \"$(mariadb -N -e 'SELECT @@global.binlog_expire_logs_seconds')\" = 259200 ] && ( " + T8_SEC + " )"),
      chk('서버는 재시작되지 않았다 (운영 중인 서버다)', "[ \"$(mariadb -N -e 'SELECT @@global.net_read_timeout')\" = 61 ]")])

# ---------------------------------------------------------------- 9 객관식·빈칸·순서
b.choice('MySQL 문서에서 본 SET PERSIST 를 MariaDB 10.6 에서 실행하면',
         'MySQL 8 문서에서 "재시작해도 남는 설정 변경"으로 `SET PERSIST max_connections=300` 을 소개한 것을 보고, 이 MariaDB 10.6 서버(관리자 계정)에서 그대로 실행했습니다. 어떻게 될까요?',
         'MySQL 과 MariaDB 는 같은 뿌리지만 이 문법만큼은 같은 기능이 없습니다. 서버가 이 문장을 SQL 로 이해하는 단계에서 일어나는 일을 생각해 보세요.',
         ['문법 오류(ERROR 1064)가 나고 값은 안 바뀐다', '값은 바로 바뀌지만 서버를 재시작하면 원래 값으로 돌아간다', '값이 바뀌고 설정 파일에도 한 줄이 자동으로 추가된다', '경고만 나오고 아무 일도 하지 않은 채 성공으로 끝난다'], 0,
         '이 MariaDB 10.6 에서 실행하면 `ERROR 1064 (42000): You have an error in your SQL syntax; ... near \'max_connections=300\'` 가 나고 값은 그대로입니다. `SET PERSIST` 는 MySQL 8 의 문법이고 MariaDB 에는 없습니다. '
         '`SET GLOBAL max_connections=300` 은 바로 바뀌지만 메모리에만 있어서 재시작하면 사라지므로, 재시작 뒤에도 남기려면 설정 파일(`/etc/mysql/mariadb.conf.d/` 의 .cnf 파일)에도 적어야 합니다. 어떤 변수가 SET GLOBAL 로 바뀐 것인지는 `information_schema.system_variables` 의 `GLOBAL_VALUE_ORIGIN` 이 `SQL` 인지로 압니다.')
b.fill('변수 값이 어느 설정 파일에서 왔는지 보기', '`expire_logs_days` 의 현재 값과 **그 값을 정한 설정 파일의 경로**를 한 번에 보는 문장입니다. 빈칸에 알맞은 열 이름을 고르세요.',
       '이 표에는 값이 어떤 종류의 출처에서 왔는지 알려 주는 열과, 파일 경로를 알려 주는 열이 따로 있습니다.',
       "SELECT variable_name, global_value, {0} FROM information_schema.system_variables WHERE variable_name = 'EXPIRE_LOGS_DAYS';",
       ['GLOBAL_VALUE_PATH', 'GLOBAL_VALUE_ORIGIN', 'DEFAULT_VALUE', 'SESSION_VALUE', 'READ_ONLY'], [0],
       '`GLOBAL_VALUE_PATH` 는 값을 정한 설정 파일의 경로(예: `/etc/mysql/mariadb.conf.d/50-server.cnf`)를 보여 줍니다. `GLOBAL_VALUE_ORIGIN` 은 값이 설정 파일(CONFIG)에서 왔는지, SET GLOBAL(SQL)로 왔는지, 컴파일 기본값(COMPILE-TIME)인지만 알려 주고 어느 파일인지는 말하지 않습니다. '
       '`DEFAULT_VALUE` 는 아무것도 설정하지 않았을 때의 기본값, `SESSION_VALUE` 는 이 연결의 값, `READ_ONLY` 는 실행 중에 바꿀 수 있는지를 알려 줍니다.')
b.order('특정 위치에서만 로그인이 거부될 때 원인을 좁혀 고치는 순서',
        '앱 서버에서는 되는데 DB 서버 안에서만 `ERROR 1045 Access denied for user \'app\'@\'localhost\'` 로 거부되는 문제를 풉니다. 작업은 오류 메시지를 읽는 것에서 시작합니다. 그 메시지에서 읽은 계정 이름으로 같은 이름의 계정 행들을 모두 나열하고, '
        '나열된 행이 눈앞에 있어야 그 접속 위치를 어느 행이 받는지 판단할 수 있습니다. 어느 행이 받는지 알기 전에는 아무 계정도 고치지 않으며, 고친 뒤에는 처음 실패했던 바로 그 위치에서 다시 접속해 확인하는 것으로 끝납니다. 올바른 순서로 놓으세요.',
        '앞 단계의 결과가 다음 단계에 필요한 입력인지 따져 보세요. 계정을 바꾸는 단계는 어디에 와야 할까요.',
        ['처음 실패했던 바로 그 위치에서 다시 접속해 `CURRENT_USER()` 로 어느 계정으로 들어왔는지 확인한다', '`mysql.user` 에서 같은 이름의 계정 행을 모두 나열한다', '문제가 되는 계정 한 개만 고치거나 지운다',
         '거부 메시지에 적힌 계정 이름과 접속 위치를 읽는다', '그 접속 위치에 어느 행이 맞는지(어느 행이 먼저 이기는지) 판단한다'], [3, 1, 4, 2, 0],
        '거부 메시지의 `\'app\'@\'localhost\'` 에서 이름과 접속 위치를 읽어야 같은 이름의 행을 거를 수 있고, 행을 모두 나열해야 접속 위치에 가장 구체적으로 맞는 행(서버는 그 한 행으로만 인증합니다)을 판단할 수 있습니다. '
        '판단하기 전에 고치면 엉뚱한 계정을 지우거나 권한을 넓히게 되고, 고친 뒤에는 실패했던 그 위치에서 다시 접속해야 고쳐졌다고 말할 수 있습니다. 같은 이름의 계정이 둘 이상이고 한쪽이 다른 쪽을 가리는 경우 `USER()` 와 `CURRENT_USER()` 가 다르게 나옵니다.')

b.advanced = True

if __name__ == '__main__':
    preview(b)
