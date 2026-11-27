import sys, os, base64; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 793: MariaDB 운영 실습 5 (단원 20 "MariaDB 운영 기초" 의 실습 짝). 방향(사용자 결정): SQL 을 쓰는 연습이 아니라, 서버의 실제 상태(계정 목록·권한 출력·설정 파일·오류 로그·파일 크기)를
# 읽고 가장 작은 변경으로 고치는 판단을 훈련한다. 기존 실습 세트(502·503·507·513·514·524·559·560·561·665·707·727·742·768·772·773·784)와 단원 20 퀴즈(158·332·402·403·507·524·559)를 모두 비교했다.
# 비교한 세트와 이 세트의 새 각도(해당 도구·상황을 DB 에서 질의해 확인했다):
#  1 같은 계정 이름이 접속 위치마다 따로 있어 서버 안에서만 INSERT 가 거부 (507 은 계정을 새로 만들거나 host 를 바꾸는 설계, 524 는 익명·무비밀번호 계정 정리, 665 는 접속 수 제한. 'app'@'localhost' 가 'app'@'%' 를 가리는 매칭 순서를 읽는 과제는 없다)
#  2 SHOW GRANTS 에서 역할(ROLE) 한 줄로 들어오는 쓰기 권한 (507 은 역할을 만들어 주는 쪽, 332·158 은 직접 권한. 이미 준 역할에서 한 계정만 빼면서 같은 역할의 다른 계정은 지키는 과제는 없다)
#  3 야간 작업 뒤에도 줄지 않는 ibtmp1: 읽기 전용 변수라 설정 파일 + 재시작이 필요하고 상한(max)을 건다 (513 은 binlog PURGE·DATA_FREE·du, 768 은 메모리 임시 테이블 한도. 임시 테이블스페이스는 DB 어디에도 없다)
#  4 서버 max_allowed_packet 은 이미 넉넉한데 큰 한 줄을 읽는 쪽(클라이언트)이 ERROR 2013 으로 끊김 (727 은 큰 행을 '복원'할 때 서버 쪽 값을 올리는 과제. 방향(읽기)과 한도의 주인이 다르다)
#  5 설정을 추가한 뒤 서버가 안 뜸: 로그 폴더가 없다 → 만든 뒤 권한 오류로 두 단계 (514 는 변수 이름 오타와 데이터 폴더 권한, 513 은 에러 로그 읽기 한 단계. binlog 를 지우지 않고 의도한 경로로 살려야 한다)
#  6 서버 기본 문자셋이 다른 설정 파일에서 latin1 로 덮여 새 DB 가 한글을 못 저장 (560 은 이미 있는 표를 변환하고 접속 문자셋을 맞추는 과제, 읽기만 하는 server 문자셋 질문. 앞으로 만드는 DB 의 기본값과 문자셋·정렬 규칙 짝은 없다)
#  7 CONVERT_TZ 에 시간대 이름을 쓰면 NULL (560 은 +09:00 오프셋을 쓰라고만 하고 시간대 표 적재는 하지 않는다)
# 객관식(같은 옵션이 두 설정 파일에 있을 때 재시작 뒤 값: 634 의 '설정 파일에 영구로 적기' 와 달리 파일 간 우선순위), 빈칸(계정에 부여된 역할 목록을 보는 information_schema 표),
# 순서(디스크가 찬 primary 의 binlog 를 replica 위치를 확인한 뒤 정리: 513 의 PURGE 과제는 replica 를 보지 않는다)

def put(path, text):
    return f"echo {base64.b64encode(text.encode()).decode()} | base64 -d > {path}"

b = SetBuilder(793, 'MariaDB 운영 실습 5: 서버 안에서만 거부되는 계정, 역할로 들어온 쓰기 권한, 줄지 않는 임시 파일, 클라이언트의 패킷 한도, 안 뜨는 서버, 새 DB 의 문자셋, 시간대 이름 변환',
               '운영 중인 MariaDB 의 실제 상태를 읽고 판단하는 연습입니다. 같은 이름의 계정이 접속 위치마다 다르게 인증되는 경우, SHOW GRANTS 에 역할로만 나타나는 쓰기 권한, 야간 작업 뒤에도 줄지 않는 임시 테이블스페이스, 서버 한도를 올려도 끊기는 큰 문서 내보내기, 설정을 추가한 뒤 시작하지 못하는 서버, 앞으로 만드는 DB 의 기본 문자셋, 시간대 이름으로 변환하면 NULL 이 나오는 서버를 다룹니다. 정답은 SQL 문법이 아니라 계정 목록·오류 로그·설정 파일·변수 값에서 원인을 읽는 판단입니다.',
               'linux-db', '데이터베이스', 20, 90, '🛠️',
               [{"title": "계정 이름과 접속 위치", "url": "https://mariadb.com/kb/en/create-user/#account-names"}, {"title": "역할(ROLE) 개요", "url": "https://mariadb.com/kb/en/roles_overview/"},
                {"title": "InnoDB 임시 테이블스페이스", "url": "https://mariadb.com/kb/en/innodb-system-variables/#innodb_temp_data_file_path"}, {"title": "max_allowed_packet", "url": "https://mariadb.com/kb/en/server-system-variables/#max_allowed_packet"},
                {"title": "mysql_tzinfo_to_sql", "url": "https://mariadb.com/kb/en/mysql_tzinfo_to_sql/"}, {"title": "옵션 파일", "url": "https://mariadb.com/kb/en/configuring-mariadb-with-option-files/"}], 793)

STOP = "mariadb-admin shutdown >/dev/null 2>&1; for i in $(seq 1 30); do mariadb-admin ping >/dev/null 2>&1 || break; sleep 0.5; done"
CFG0 = '/var/tmp/.mycnf793'
RESET = f"[ -d {CFG0} ] || cp -a /etc/mysql {CFG0}; if ! diff -rq /etc/mysql {CFG0} >/dev/null 2>&1; then {STOP}; rm -rf /etc/mysql; cp -a {CFG0} /etc/mysql; fi"
ELOG = '/var/log/mysql/error.log'

def prep(sql='', cfgs=()):
    """/etc/mysql 을 처음 상태로 되돌리고(바뀌었으면 서버를 내렸다 올린다), cfgs 가 있으면 설정을 두고 서버를 다시 띄운 뒤 sql 을 넣는다"""
    s = RESET + "; rm -f /root/.my.cnf; mkdir -p /srv/lab"
    if cfgs:
        s += "; " + STOP + "; " + "; ".join(put(p, t) for p, t in cfgs)
    s += "; " + DBUP
    if sql:
        s += "; " + put('/tmp/.s793.sql', sql) + "; mariadb --default-character-set=utf8mb4 < /tmp/.s793.sql; rm -f /tmp/.s793.sql"
    return s

# 설정 파일 값을 '서버가 읽는 모양' 그대로 꺼내는 조각. 파일이 여럿이면 나중에 읽힌 것이 마지막 줄에 나온다
PD = "mariadbd --print-defaults 2>/dev/null | tr ' ' '\\n'"
def pd_last(opt):
    o = opt.replace('_', '[-_]')
    return PD + " | grep -E '^--" + o + "=' | tail -1 | cut -d= -f2-"

# ---------------------------------------------------------------- 1 같은 계정, 접속 위치가 다르면 다른 권한
WEB = "#!/bin/sh\n# 앱 서버가 DB 에 접속하는 방식 (DB 서버의 주소로 TCP 접속)\nIP=$(hostname -i | awk '{print $1}')\nmariadb -uapp -pAppPw7 -h\"$IP\" shop -e \"INSERT INTO orders VALUES (1001,'web') ON DUPLICATE KEY UPDATE item='web'; SELECT 'saved' AS result\"\n"
NIGHT = "#!/bin/sh\n# 이 서버 안에서 도는 야간 적재 (같은 서버의 소켓으로 접속)\nmariadb -uapp -pAppPw7 shop -e \"INSERT INTO orders VALUES (2001,'night') ON DUPLICATE KEY UPDATE item='night'; SELECT 'saved' AS result\"\n"
T1_SQL = ("DROP DATABASE IF EXISTS shop; CREATE DATABASE shop; CREATE TABLE shop.orders (id BIGINT PRIMARY KEY, item VARCHAR(20) NOT NULL) ENGINE=InnoDB; INSERT INTO shop.orders VALUES (1,'pen'),(2,'ink'),(3,'pad'); "
          "DROP DATABASE IF EXISTS hr; CREATE DATABASE hr; CREATE TABLE hr.salaries (id INT, amt INT); INSERT INTO hr.salaries VALUES (1,100); "
          "DROP USER IF EXISTS 'app'@'%'; DROP USER IF EXISTS 'app'@'localhost'; DROP USER IF EXISTS 'batch'@'localhost'; "
          "CREATE USER 'app'@'%' IDENTIFIED BY 'AppPw7'; GRANT SELECT, INSERT, UPDATE, DELETE ON shop.* TO 'app'@'%'; "
          "CREATE USER 'app'@'localhost' IDENTIFIED BY 'AppPw7'; GRANT SELECT ON shop.* TO 'app'@'localhost'; "
          "CREATE USER 'batch'@'localhost' IDENTIFIED BY 'BatchPw5'; GRANT SELECT ON shop.* TO 'batch'@'localhost';")
T1_SETUP = prep(T1_SQL, [('/etc/mysql/mariadb.conf.d/60-bind.cnf', "[mysqld]\nbind-address=0.0.0.0\n")]) + "; " + put('/srv/lab/web_save.sh', WEB) + "; " + put('/srv/lab/nightly_load.sh', NIGHT)
IPV = "IP=$(hostname -i | awk '{print $1}'); "
T1_PRIV = (IPV + "for h in '' \"-h$IP\"; do "
           "g=$(mariadb -uapp -pAppPw7 $h shop -N -e 'SHOW GRANTS' 2>/dev/null | grep -v '^GRANT USAGE ON \\*\\.\\*' | sed 's/ TO .*//' | sort -u); "
           "[ \"$g\" = 'GRANT SELECT, INSERT, UPDATE, DELETE ON `shop`.*' ] || exit 1; "
           "mariadb -uapp -pAppPw7 $h -N -e 'SHOW GRANTS' 2>/dev/null | grep -q 'GRANT OPTION' && exit 1; "
           "if mariadb -uapp -pAppPw7 $h -e 'CREATE TABLE shop.zz793 (a INT)' >/dev/null 2>&1; then mariadb -e 'DROP TABLE shop.zz793'; exit 1; fi; "
           "if mariadb -uapp -pAppPw7 $h -N -e 'SELECT COUNT(*) FROM hr.salaries' >/dev/null 2>&1; then exit 1; fi; done; exit 0")
b.nt('서버 안에서 도는 야간 적재만 저장이 거부된다: 같은 app 계정인데 앱 서버에서는 잘 된다',
     "쇼핑몰 앱 서버는 `app` 계정으로 DB 에 접속해 주문을 저장하고 잘 동작합니다(`sh /srv/lab/web_save.sh` 는 DB 서버의 주소(IP)로 접속하는 앱의 방식을 흉내 냅니다). "
     "그런데 이 DB 서버 안에서 도는 야간 적재 스크립트 `sh /srv/lab/nightly_load.sh` 는 **같은 `app` 계정에 같은 비밀번호인데도** 저장이 거부됩니다. 두 스크립트를 실행해 보고 오류를 읽으세요.\n\n"
     "앱 서버든 야간 스크립트든 `shop` 의 주문을 **조회·추가·수정·삭제**만 하면 됩니다. 어느 쪽으로 접속하든 `app` 의 권한이 그보다 넓어지면 안 됩니다. 다른 업무용 계정(`batch`)은 건드리지 마세요. 스크립트 파일은 고치지 않아도 됩니다.",
     '계정 이름은 `이름@접속위치` 두 부분입니다. 같은 이름의 계정이 접속 위치마다 따로 있을 수 있고, 서버는 접속한 뒤 어느 계정으로 인정했는지를 함수로 알려 줍니다. 계정 목록(user·host 두 열)과 각 계정의 권한을 비교해 보세요.',
     "sh /srv/lab/web_save.sh        # saved\n"
     "sh /srv/lab/nightly_load.sh    # ERROR 1142: INSERT command denied to user 'app'@'localhost'\n"
     "mariadb -uapp -pAppPw7 -e 'SELECT USER(), CURRENT_USER()'    # app@localhost app@localhost\n"
     "mariadb -e \"SELECT user, host FROM mysql.user WHERE user='app'\"\n"
     "mariadb -e \"SHOW GRANTS FOR 'app'@'localhost'; SHOW GRANTS FOR 'app'@'%'\"\n"
     "mariadb -e \"DROP USER 'app'@'localhost'\"\n"
     "sh /srv/lab/nightly_load.sh    # saved\n\n"
     "# 서버는 접속한 위치에 가장 구체적으로 맞는 계정 한 개를 고릅니다. 소켓·localhost 접속에는 'app'@'%' 보다 'app'@'localhost' 가 먼저 맞아서, SELECT 만 가진 옛 계정으로 인증됩니다. IP 로 접속하는 앱 서버는 'app'@'%' 로 인증되어 쓰기가 됩니다. "
     "고치는 방법은 가려 버리는 'app'@'localhost' 를 지우는 것이 가장 단순합니다(그러면 localhost 접속도 'app'@'%' 에 맞습니다). 대신 'app'@'localhost' 에 같은 네 권한만 주는 것도 됩니다. ALL PRIVILEGES 로 넓히면 안 됩니다.",
     T1_SETUP,
     [chk('서버 안(소켓)에서 app 계정으로 접속해 주문을 저장할 수 있다',
          "t=$(date +%s%N); mariadb -uapp -pAppPw7 shop -e \"INSERT INTO orders VALUES ($t,'chk')\" >/dev/null 2>&1; r=$?; mariadb shop -e \"DELETE FROM orders WHERE id=$t\"; exit $r"),
      chk('서버 주소(IP)로 접속하는 앱의 저장도 계속 된다',
          IPV + "t=$(date +%s%N); mariadb -uapp -pAppPw7 -h\"$IP\" shop -e \"INSERT INTO orders VALUES ($t,'chk')\" >/dev/null 2>&1; r=$?; mariadb shop -e \"DELETE FROM orders WHERE id=$t\"; exit $r"),
      chk('어느 쪽으로 접속하든 app 의 권한은 shop 의 조회·추가·수정·삭제뿐이다', T1_PRIV),
      chk('업무용 계정 batch 는 그대로다',
          "[ \"$(mariadb -N -e \"SELECT COUNT(*) FROM mysql.user WHERE user='batch' AND host='localhost'\")\" = 1 ] && mariadb -ubatch -pBatchPw5 shop -N -e 'SELECT COUNT(*) FROM orders' >/dev/null 2>&1 && ! mariadb -ubatch -pBatchPw5 shop -e 'DELETE FROM orders WHERE id=-1' >/dev/null 2>&1")])

# ---------------------------------------------------------------- 2 역할로 들어온 쓰기 권한
T2_SQL = ("DROP DATABASE IF EXISTS shop; CREATE DATABASE shop; CREATE TABLE shop.orders (id BIGINT PRIMARY KEY, item VARCHAR(20) NOT NULL) ENGINE=InnoDB; INSERT INTO shop.orders VALUES (1,'pen'),(2,'ink'),(3,'pad'); "
          "DROP DATABASE IF EXISTS hr; CREATE DATABASE hr; CREATE TABLE hr.salaries (id INT, amt INT); INSERT INTO hr.salaries VALUES (1,100); "
          "DROP USER IF EXISTS 'report'@'%'; DROP USER IF EXISTS 'deploy'@'localhost'; DROP ROLE IF EXISTS ops_rw; "
          "CREATE ROLE ops_rw; GRANT INSERT, UPDATE, DELETE ON shop.* TO ops_rw; "
          "CREATE USER 'report'@'%' IDENTIFIED BY 'RepPw9'; GRANT SELECT ON shop.* TO 'report'@'%'; GRANT ops_rw TO 'report'@'%'; SET DEFAULT ROLE ops_rw FOR 'report'@'%'; "
          "CREATE USER 'deploy'@'localhost' IDENTIFIED BY 'DepPw3'; GRANT ops_rw TO 'deploy'@'localhost'; SET DEFAULT ROLE ops_rw FOR 'deploy'@'localhost';")
RP = "mariadb -ureport -pRepPw9 -h127.0.0.1 shop"
b.nt('조회만 하는 줄 알았던 분석 계정이 주문 행을 지울 수 있다',
     "분석팀이 쓰는 `report` 계정은 `shop` 을 **조회만** 해야 합니다. 그런데 분석 도구가 실수로 주문 행을 지워 버린 일이 있었습니다. 이 계정(접속은 `mariadb -ureport -pRepPw9 shop`)이 왜 지울 수 있는지 찾아서, **`report` 가 `shop` 조회만 되게** 고치세요.\n\n"
     "같은 서버의 배포 계정 `deploy`(`mariadb -udeploy -pDepPw3 shop`)는 쓰기를 계속 해야 하니, 그 계정이 쓰는 것은 아무것도 망가뜨리지 마세요. `report` 는 **어떤 방법으로도 쓰기 권한을 다시 켤 수 없어야** 하고, 비밀번호와 조회 권한은 그대로여야 합니다.",
     '계정에 직접 준 권한(SELECT 한 줄)만 보면 쓰기가 어디서 오는지 설명이 안 됩니다. 권한 목록 출력에 권한이 아닌 다른 종류의 줄이 있는지 보고, 그것이 무엇을 가져오는지 따라가 보세요. 그것을 만든 쪽과 받은 쪽 중 어느 쪽을 바꿔야 다른 계정이 안전한지도 생각하세요.',
     "mariadb -e \"SHOW GRANTS FOR 'report'@'%'\"        # GRANT ops_rw TO report 가 보인다\n"
     "mariadb -e \"SHOW GRANTS FOR ops_rw\"                # INSERT, UPDATE, DELETE ON shop.*\n"
     "mariadb -e \"SELECT * FROM information_schema.APPLICABLE_ROLES\"   # deploy 도 같은 역할을 받는다\n"
     "mariadb -e \"REVOKE ops_rw FROM 'report'@'%'\"\n"
     "mariadb -ureport -pRepPw9 -h127.0.0.1 shop -e 'DELETE FROM orders WHERE id=-1'    # ERROR 1142\n\n"
     "# report 는 직접 권한은 SELECT 뿐인데 역할 ops_rw 를 받고 기본 역할로 지정되어 있어서 접속하면 쓰기 권한이 켜집니다. 역할 자체를 지우거나 역할의 권한을 줄이면 같은 역할을 쓰는 deploy 가 쓰기를 못 합니다. 그래서 report 에게서만 역할을 회수합니다. "
     "SET DEFAULT ROLE NONE 만 하면 접속 직후에는 안 켜져도 report 가 SET ROLE ops_rw 로 직접 켤 수 있으므로 부족합니다.",
     prep(T2_SQL),
     [chk('report 로 접속해 shop 의 주문을 조회할 수 있다', RP + " -N -e 'SELECT COUNT(*) FROM orders' >/dev/null 2>&1"),
      chk('report 는 shop 에 추가·수정·삭제를 할 수 없다',
          "r=0; " + RP + " -e \"INSERT INTO orders VALUES (9002,'x')\" >/dev/null 2>&1 && r=1; mariadb shop -e 'DELETE FROM orders WHERE id=9002'; "
          + RP + " -e \"UPDATE orders SET item='x' WHERE id=-1\" >/dev/null 2>&1 && r=1; " + RP + " -e 'DELETE FROM orders WHERE id=-1' >/dev/null 2>&1 && r=1; exit $r"),
      chk('report 는 어떤 방법으로도 쓰기를 다시 켤 수 없고 다른 DB 도 못 읽는다',
          "if " + RP + " -e 'SET ROLE ops_rw; DELETE FROM orders WHERE id=-1' >/dev/null 2>&1; then exit 1; fi; if " + RP + " -N -e 'SELECT COUNT(*) FROM hr.salaries' >/dev/null 2>&1; then exit 1; fi; exit 0"),
      chk('deploy 가 쓰던 권한은 그대로다',
          "t=$(date +%s%N); mariadb -udeploy -pDepPw3 shop -e \"INSERT INTO orders VALUES ($t,'d')\" >/dev/null 2>&1; r=$?; mariadb shop -e \"DELETE FROM orders WHERE id=$t\"; [ $r = 0 ] && "
          "[ \"$(mariadb -N -e \"SHOW GRANTS FOR ops_rw\" | grep -c 'GRANT INSERT, UPDATE, DELETE ON `shop`.')\" = 1 ]")])

# ---------------------------------------------------------------- 3 줄지 않는 ibtmp1
NIGHTLY = "#!/bin/sh\n# 야간 보고서 작업: 임시 테이블에 9만 행을 담았다가 끝나면 버린다\nmariadb shop -N -e \"CREATE TEMPORARY TABLE stage (id INT PRIMARY KEY AUTO_INCREMENT, p VARCHAR(200)) ENGINE=InnoDB; INSERT INTO stage(p) SELECT REPEAT('a',190) FROM seq_1_to_90000; SELECT COUNT(*) FROM stage\"\n"
T3_SETUP = (prep("DROP DATABASE IF EXISTS shop; CREATE DATABASE shop;", [('/etc/mysql/mariadb.conf.d/60-lab.cnf', "[mysqld]\nmax_connections=130\n")]) + "; " + put('/srv/lab/nightly_report.sh', NIGHTLY)
            + "; mariadb shop -e \"CREATE TEMPORARY TABLE big (id INT PRIMARY KEY AUTO_INCREMENT, p VARCHAR(200)) ENGINE=InnoDB; INSERT INTO big(p) SELECT REPEAT('a',190) FROM seq_1_to_550000\"")
T3_BYTES = "awk '{n=$0+0; u=substr($0,length($0),1); if(u~/[Kk]/)n*=1024; else if(u~/[Mm]/)n*=1048576; else if(u~/[Gg]/)n*=1073741824; print n}'"
T3_V = ("v=$(mariadb -N -e 'SELECT @@global.innodb_temp_data_file_path'); m=$(echo \"$v\" | sed -n 's/.*:max:\\([0-9]*[KkMmGg]\\{0,1\\}\\).*/\\1/p'); "
        "case \"$v\" in *autoextend*) ;; *) m=$(echo \"$v\" | sed -n 's/^[^:]*:\\([0-9]*[KkMmGg]\\{0,1\\}\\)$/\\1/p');; esac; ")
b.nt('야간 작업이 끝나도 데이터 폴더의 임시 파일 하나가 줄지 않고 커져만 간다',
     "DB 서버의 데이터 폴더(`/var/lib/mysql`)에서 가장 큰 파일이 `ibtmp1` 이고 200MB 를 넘었습니다(`ls -l /var/lib/mysql/ibtmp1`). 어젯밤 임시 테이블을 많이 쓴 작업이 이 파일을 키웠는데, 작업이 끝나도 줄지 않았습니다. 이 서버는 디스크 여유가 빠듯합니다.\n\n"
     "두 가지를 하세요. **이 파일이 앞으로 다시 커져도 128MB 를 넘지 못하게** 막고, **지금 불어난 만큼의 공간도 돌려받으세요.** 야간 작업 `sh /srv/lab/nightly_report.sh`(임시 테이블에 9만 행을 담는 일반적인 작업)는 그 한도 안에서 정상 종료되어야 합니다. "
     "서버를 다시 시작해도 같은 한도여야 하고, 설정 파일에 있는 `max_connections=130` 은 그대로 두세요. 서버 시작은 `nohup mysqld_safe >/dev/null 2>&1 &` 입니다.",
     '이 파일의 크기와 한도를 정하는 서버 변수가 무엇인지, 그 변수를 실행 중에 바꿀 수 있는지부터 확인해 보세요. 바꿀 수 없다면 어떤 순서로 해야 하는지, 파일이 처음 크기로 돌아오는 때는 언제인지 생각해 보세요.',
     "ls -l /var/lib/mysql/ibtmp1\n"
     "mariadb -e \"SELECT @@innodb_temp_data_file_path\"                  # ibtmp1:12M:autoextend (상한 없음)\n"
     "mariadb -e \"SET GLOBAL innodb_temp_data_file_path='ibtmp1:12M:autoextend:max:128M'\"   # ERROR 1238 읽기 전용 변수\n"
     "printf '[mysqld]\\ninnodb_temp_data_file_path=ibtmp1:12M:autoextend:max:128M\\n' > /etc/mysql/mariadb.conf.d/70-ibtmp.cnf\n"
     "mariadb-admin shutdown\nfor i in $(seq 1 30); do mariadb-admin ping >/dev/null 2>&1 || break; sleep 0.5; done\n"
     "nohup mysqld_safe >/dev/null 2>&1 &\nfor i in $(seq 1 60); do mariadb -e 'select 1' >/dev/null 2>&1 && break; sleep 0.5; done\n"
     "ls -l /var/lib/mysql/ibtmp1                                        # 12MB 로 새로 만들어진다\n"
     "sh /srv/lab/nightly_report.sh                                      # 90000\n\n"
     "# 임시 테이블스페이스 ibtmp1 은 CREATE TEMPORARY TABLE(InnoDB)이 쓰는 공간이라, 한 번 늘어나면 임시 테이블을 모두 지워도 줄지 않고 서버를 다시 시작할 때만 처음 크기로 새로 만들어집니다. "
     "한도를 정하는 innodb_temp_data_file_path 는 읽기 전용 변수라 설정 파일에 쓰고 재시작해야 합니다. 상한(max)을 128MB 이하로 걸되, 작업이 필요로 하는 만큼(이 작업은 수십 MB)은 허용해야 합니다.",
     T3_SETUP,
     [chk('실행 중인 서버의 임시 테이블스페이스에 128MB 이하의 상한이 걸려 있다', T3_V + "b=$(echo \"$m\" | " + T3_BYTES + "); [ -n \"$m\" ] && [ \"$b\" -gt 0 ] && [ \"$b\" -le 134217728 ]"),
      chk('재시작해도 같은 한도가 되도록 설정 파일에도 같은 값이 있다', T3_V + "f=$(" + pd_last('innodb_temp_data_file_path') + "); [ -n \"$f\" ] && [ \"$f\" = \"$v\" ]"),
      chk('야간 작업이 그 한도 안에서 정상 종료된다', "[ \"$(timeout 12 sh /srv/lab/nightly_report.sh 2>/dev/null)\" = 90000 ]"),
      chk('설정 파일의 다른 값은 그대로다', "[ \"$(mariadb -N -e 'SELECT @@max_connections')\" = 130 ] && [ \"$(" + pd_last('max_connections') + ")\" = 130 ]")])

# ---------------------------------------------------------------- 4 클라이언트의 패킷 한도
EXPORT = "#!/bin/sh\n# 문서 한 건을 파일로 내보낸다. 사용법: export_doc.sh 문서번호\nmkdir -p /srv/lab/out\nmariadb -N shop -e \"SELECT body FROM docs WHERE id=$1\" > /srv/lab/out/doc_$1.txt\n"
T4_SQL = ("DROP DATABASE IF EXISTS shop; CREATE DATABASE shop; CREATE TABLE shop.docs (id INT PRIMARY KEY, title VARCHAR(30), body LONGTEXT) ENGINE=InnoDB; "
          "INSERT INTO shop.docs VALUES (1,'contract',REPEAT(MD5(RAND()),655360)),(3,'memo',REPEAT(MD5(RAND()),300));")
T4_SETUP = prep(T4_SQL, [('/etc/mysql/mariadb.conf.d/60-big.cnf', "[mysqld]\nmax_allowed_packet=64M\n")]) + "; rm -rf /srv/lab/out; " + put('/srv/lab/export_doc.sh', EXPORT)
def t4_same(i):
    return ("rm -f /srv/lab/out/doc_" + i + ".txt; timeout 12 sh /srv/lab/export_doc.sh " + i + " >/dev/null 2>&1; f=/srv/lab/out/doc_" + i + ".txt; [ -s $f ] || exit 1; "
            "n=$(mariadb -N shop -e 'SELECT LENGTH(body) FROM docs WHERE id=" + i + "'); [ \"$(stat -c %s $f)\" -eq $((n + 1)) ] || exit 1; "
            "a=$(mariadb -N shop -e 'SELECT MD5(body) FROM docs WHERE id=" + i + "'); c=$(head -c $n $f | md5sum | awk '{print $1}'); rm -f $f; [ \"$a\" = \"$c\" ]")
b.nt('큰 계약서 한 건만 내보내기가 ERROR 2013 으로 끊긴다: 서버 설정은 이미 넉넉하다',
     "`sh /srv/lab/export_doc.sh 문서번호` 는 `shop.docs` 의 문서 한 건을 `/srv/lab/out/doc_번호.txt` 파일로 내보내는 야간 스크립트입니다. 문서 3번(메모)은 잘 내보내지는데, **1번(약 20MB 짜리 계약서)** 만 "
     "`ERROR 2013 (HY000): Lost connection to server during query` 로 실패합니다. 서버에는 큰 문서를 받을 수 있도록 이미 넉넉한 설정을 해 두었다고 합니다(서버는 다시 시작하지 않습니다).\n\n"
     "스크립트를 실행해 오류를 보고, **1번 문서도 DB 에 든 내용 그대로** 파일로 나오게 만드세요. 파일 끝에 줄바꿈 하나가 붙는 것은 괜찮습니다. 3번 문서와 서버의 설정은 지금처럼 동작해야 합니다.",
     '서버만 한도가 있는 것이 아닙니다. 서버에 접속해 결과를 받는 프로그램에도 한 번에 받을 수 있는 크기 제한이 있을 수 있습니다. 두 값을 각각 확인해 보고(`SHOW VARIABLES`, 접속 프로그램의 `--help`), 어느 쪽이 작은지 비교해 보세요.',
     "sh /srv/lab/export_doc.sh 3 && ls -l /srv/lab/out\n"
     "sh /srv/lab/export_doc.sh 1        # ERROR 2013\n"
     "mariadb -N -e 'SELECT @@global.max_allowed_packet'     # 67108864 (서버는 충분)\n"
     "mariadb --help | grep max-allowed-packet               # 클라이언트 기본값 16777216\n"
     "printf '[client]\\nmax_allowed_packet=64M\\n' > /etc/mysql/mariadb.conf.d/70-client.cnf\n"
     "sh /srv/lab/export_doc.sh 1\nls -l /srv/lab/out\n\n"
     "# 이 서버의 max_allowed_packet(64MB)은 충분합니다. 하지만 mariadb 클라이언트도 받을 수 있는 한 덩어리의 크기를 자기 max_allowed_packet 으로 제한하고 기본값은 16MB 라서, 20MB 짜리 값을 받는 순간 연결을 끊고 'Lost connection' 이라고만 알립니다(서버 오류가 아닙니다). "
     "옵션 파일의 [client] 구역(또는 명령줄의 --max-allowed-packet)으로 클라이언트 값을 올립니다. 서버의 값을 더 올려도 소용없습니다(받는 쪽의 한도 때문입니다).",
     T4_SETUP,
     [chk('1번 문서가 DB 의 내용과 같게 파일로 내보내진다', t4_same('1')),
      chk('3번 문서도 그대로 내보내진다', t4_same('3')),
      chk('서버의 한도를 줄여서 해결하지 않았다', "[ \"$(mariadb -N -e 'SELECT @@global.max_allowed_packet >= 22000000')\" = 1 ] && [ \"$(mariadb -N shop -e 'SELECT LENGTH(body) FROM docs WHERE id=1')\" = 20971520 ]")])

# ---------------------------------------------------------------- 5 안 뜨는 서버: 로그 폴더
T5_SQL = "DROP DATABASE IF EXISTS shop; CREATE DATABASE shop; CREATE TABLE shop.items (id INT PRIMARY KEY, name VARCHAR(20)); INSERT INTO shop.items VALUES (1,'apple'),(2,'pear'),(3,'grape');"
T5_SETUP = (prep(T5_SQL) + "; " + STOP + "; rm -rf /var/log/binlog; mkdir -p /var/log/mysql; chown mysql:mysql /var/log/mysql; rm -f " + ELOG + "; "
            + put('/etc/mysql/mariadb.conf.d/99-errlog.cnf', "[mysqld_safe]\nskip_syslog\nlog_error=" + ELOG + "\n") + "; "
            + put('/etc/mysql/mariadb.conf.d/70-replication.cnf', "[mysqld]\n# 복제 준비 (이번에 추가)\nlog_bin=/var/log/binlog/mariadb-bin\nserver_id=1\nmax_connections=120\n") + "; "
            + "(nohup mysqld_safe >/dev/null 2>&1 &); for i in $(seq 1 40); do grep -q Aborting " + ELOG + " 2>/dev/null && break; sleep 0.5; done; sleep 1")
b.nt('설정을 추가하고 재시작했더니 서버가 시작하자마자 종료된다',
     "복제를 준비하려고 설정 파일에 바이너리 로그 설정을 추가한 직후 MariaDB 를 재시작했더니 **시작하자마자 종료되어 올라오지 않습니다**(`mariadb -e 'select 1'` 은 `Can't connect to local server through socket` 오류). "
     "서버는 `nohup mysqld_safe >/dev/null 2>&1 &` 로 띄우고, 오류 로그는 `/var/log/mysql/error.log` 입니다.\n\n"
     "원인을 찾아 서버를 띄우세요. 바이너리 로그는 복제 수집기가 읽는 **`/var/log/binlog/` 안에 쌓여야** 하니 경로는 바꾸지 마세요. 설정 파일의 다른 값(`max_connections=120`)과 DB 의 데이터는 그대로여야 하고, 서버를 다시 시작해도 같은 설정으로 떠야 합니다.",
     '오류 로그에서 [ERROR] 줄이 가리키는 경로를 보고, 그 경로가 지금 서버 프로세스를 실행하는 계정에게 어떤 상태인지 확인해 보세요. 한 번 고친 뒤 서버를 다시 띄우면 다른 오류가 나올 수 있으니 로그를 다시 읽으세요.',
     "grep -E 'ERROR|Aborting' /var/log/mysql/error.log          # File '/var/log/binlog/mariadb-bin.index' not found (Errcode: 2)\n"
     "grep -rn log_bin /etc/mysql/\n"
     "mkdir -p /var/log/binlog\n"
     "rm -f /var/log/mysql/error.log; nohup mysqld_safe >/dev/null 2>&1 & sleep 5\n"
     "grep -E 'ERROR|Aborting' /var/log/mysql/error.log          # Errcode: 13 Permission denied\n"
     "chown mysql:mysql /var/log/binlog\n"
     "nohup mysqld_safe >/dev/null 2>&1 &\nfor i in $(seq 1 60); do mariadb -e 'select 1' >/dev/null 2>&1 && break; sleep 0.5; done\n"
     "mariadb -e 'SELECT @@log_bin, @@log_bin_basename, @@max_connections'\n\n"
     "# 처음 오류는 폴더가 없어서(Errcode 2), 폴더를 root 로 만들고 나면 서버 계정(mysql)이 쓸 수 없어서(Errcode 13) 같은 줄이 다른 번호로 나옵니다. 로그 줄을 지워 가며 읽으면 단계가 보입니다. "
     "로그 설정을 지워 버리면 서버는 뜨지만 복제 수집기가 읽을 파일이 없어져 의도가 사라집니다. 폴더를 만들고 서버 계정에게 쓰기 권한을 주는 것이 의도를 지키는 고침입니다.",
     T5_SETUP,
     [chk('서버가 떠서 접속된다', "mariadb -e 'select 1' >/dev/null 2>&1"),
      chk('바이너리 로그가 켜져 있고 /var/log/binlog 에 쌓인다', "[ \"$(mariadb -N -e 'SELECT @@log_bin')\" = 1 ] && mariadb -N -e 'SELECT @@log_bin_basename' | grep -q '^/var/log/binlog/' && ls /var/log/binlog/*.index >/dev/null 2>&1 && ls /var/log/binlog/*.0* >/dev/null 2>&1"),
      chk('바이너리 로그가 설정한 폴더에 쓰이고, 다른 계정은 그 폴더를 마음대로 쓰지 못한다',
          "p=$(" + pd_last('log_bin') + "); case \"$p\" in /var/log/binlog/*) ;; *) exit 1;; esac; su -s /bin/sh mysql -c '[ -w /var/log/binlog ]' && [ -z \"$(find /var/log/binlog -maxdepth 0 -perm -002)\" ]"),
      chk('다른 설정과 데이터는 그대로다', "[ \"$(mariadb -N -e 'SELECT @@max_connections')\" = 120 ] && [ \"$(" + pd_last('max_connections') + ")\" = 120 ] && [ \"$(mariadb -N -e 'SELECT COUNT(*) FROM shop.items')\" = 3 ]")])

# ---------------------------------------------------------------- 6 새 DB 의 기본 문자셋
NEWT = "#!/bin/sh\n# 새 고객사 DB 와 메모 표를 만든다. 사용법: new_tenant.sh 고객사이름\nmariadb -e \"CREATE DATABASE tenant_$1\"\nmariadb tenant_$1 -e \"CREATE TABLE memo (id INT PRIMARY KEY, body VARCHAR(40))\"\n"
T6_SQL = ("DROP DATABASE IF EXISTS tenant_old; CREATE DATABASE tenant_old CHARACTER SET latin1 COLLATE latin1_swedish_ci; CREATE TABLE tenant_old.memo (id INT PRIMARY KEY, body VARCHAR(40)) CHARACTER SET latin1; "
          "INSERT INTO tenant_old.memo VALUES (1,'hello'),(2,'world');")
T6_SETUP = prep(T6_SQL, [('/etc/mysql/mariadb.conf.d/70-legacy.cnf', "[mysqld]\n# 예전 서버에서 가져온 설정\ncharacter-set-server=latin1\ncollation-server=latin1_swedish_ci\nmax_connections=77\n")]) + "; " + put('/srv/lab/new_tenant.sh', NEWT)
T6_NEW = ("n=chk793$(date +%s)$$; mariadb -e \"DROP DATABASE IF EXISTS tenant_$n\"; sh /srv/lab/new_tenant.sh $n >/dev/null 2>&1; ")
T6_DROP = "mariadb -e \"DROP DATABASE IF EXISTS tenant_$n\"; "
b.nt('새로 만든 고객사 DB 에 한글을 넣으면 물음표(?)로 저장된다',
     "고객사가 새로 가입할 때마다 `sh /srv/lab/new_tenant.sh 고객사이름` 이 DB `tenant_고객사이름` 과 그 안의 메모 표(`memo`)를 만듭니다. 이 스크립트에는 문자셋 지정이 없고 **고칠 수 없습니다.** 그런데 이렇게 새로 만든 DB 는 한글을 넣으면 `?` 로 저장됩니다.\n\n"
     "**앞으로 새로 만드는 DB** 가 한글을 온전히 저장하는 `utf8mb4` 계열이 기본이 되도록 서버를 고치세요. 지금 돌아가는 서버(재시작 없이)와, 다시 시작한 뒤 모두에 적용되어야 합니다. "
     "이미 있는 `tenant_old`(옛 데이터가 든 DB)는 이번에 건드리지 말고, 설정 파일의 `max_connections=77` 줄도 그대로 두세요. 확인할 때 한글은 `mariadb --default-character-set=utf8mb4` 로 넣으세요.",
     '새 DB 를 만들 때 따르는 기본값은 서버 전체 변수에 있습니다. 그 변수의 현재 값과, 값이 어느 설정 파일의 어느 줄에서 오는지(파일이 여럿입니다)를 찾으세요. 문자셋을 정하는 줄과 짝을 이루는 줄이 더 있는지, 한쪽만 고치면 어떻게 되는지도 살펴보세요.',
     "mariadb -e \"SELECT @@global.character_set_server, @@global.collation_server\"        # latin1 latin1_swedish_ci\n"
     "grep -rnE 'character.set.server|collation.server' /etc/mysql/\n"
     "sed -i 's/^character-set-server.*/character-set-server=utf8mb4/; s/^collation-server.*/collation-server=utf8mb4_general_ci/' /etc/mysql/mariadb.conf.d/70-legacy.cnf\n"
     "mariadb -e \"SET GLOBAL character_set_server=utf8mb4; SET GLOBAL collation_server=utf8mb4_general_ci\"\n"
     "sh /srv/lab/new_tenant.sh demo\n"
     "mariadb -e \"SELECT schema_name, default_character_set_name FROM information_schema.schemata WHERE schema_name LIKE 'tenant_%'\"\n"
     "mariadb -e 'DROP DATABASE tenant_demo'\n\n"
     "# 서버 기본 문자셋(character_set_server)과 정렬 규칙(collation_server)은 CREATE DATABASE 에 문자셋을 안 쓰면 새 DB 의 기본값이 됩니다. 이 서버에서는 50-server.cnf 의 utf8mb4 를 70-legacy.cnf 가 latin1 으로 덮고 있습니다(나중에 읽는 파일이 이깁니다). "
     "설정 파일에서 문자셋만 바꾸고 정렬 규칙을 latin1 로 두면 짝이 안 맞아 서버가 시작하지 못합니다. 이미 있는 DB 와 표의 문자셋은 서버 기본값을 바꿔도 변하지 않으므로 tenant_old 는 그대로입니다(변환은 별도 이관 작업).",
     T6_SETUP,
     [chk('새로 만든 DB 와 표가 utf8mb4 계열이 기본이다',
          T6_NEW + "d=$(mariadb -N -e \"SELECT default_character_set_name FROM information_schema.schemata WHERE schema_name='tenant_$n'\"); c=$(mariadb -N -e \"SELECT character_set_name FROM information_schema.columns WHERE table_schema='tenant_$n' AND table_name='memo' AND column_name='body'\"); "
          + T6_DROP + "[ \"$d\" = utf8mb4 ] && [ \"$c\" = utf8mb4 ]"),
      chk('새로 만든 DB 의 표에 한글을 넣고 그대로 읽을 수 있다',
          T6_NEW + "mariadb --default-character-set=utf8mb4 tenant_$n -e \"INSERT INTO memo VALUES (1,'가나다')\" >/dev/null 2>&1; r=$(mariadb --default-character-set=utf8mb4 -N tenant_$n -e \"SELECT CHAR_LENGTH(body), HEX(body) FROM memo\" 2>/dev/null | tr '\\t' ' '); "
          + T6_DROP + "[ \"$r\" = '3 EAB080EB8298EB8BA4' ]"),
      chk('설정 파일도 같은 값이고 서버가 읽을 수 있는 올바른 설정이다',
          "[ \"$(" + pd_last('character_set_server') + ")\" = utf8mb4 ] && co=$(" + pd_last('collation_server') + ") && case \"$co\" in ''|utf8mb4_*) ;; *) exit 1;; esac && mariadbd --help --verbose >/dev/null 2>&1"),
      chk('기존 tenant_old 와 다른 설정은 그대로다',
          "[ \"$(mariadb -N -e \"SELECT default_character_set_name FROM information_schema.schemata WHERE schema_name='tenant_old'\")\" = latin1 ] && [ \"$(mariadb -N -e \"SELECT character_set_name FROM information_schema.columns WHERE table_schema='tenant_old' AND column_name='body'\")\" = latin1 ] "
          "&& [ \"$(mariadb -N -e 'SELECT COUNT(*) FROM tenant_old.memo')\" = 2 ] && [ \"$(mariadb -N -e 'SELECT @@max_connections')\" = 77 ] && [ \"$(" + pd_last('max_connections') + ")\" = 77 ]")])

# ---------------------------------------------------------------- 7 시간대 이름 변환
ZSRC = "Zone Asia/Seoul 9:00 - KST\nZone Asia/Kolkata 5:30 - IST\nZone UTC 0:00 - UTC\n"
T7_SETUP = (prep() + "; if [ \"$(mariadb -N -e 'SELECT COUNT(*) FROM mysql.time_zone_name')\" != 0 ]; then mariadb mysql -e 'TRUNCATE time_zone; TRUNCATE time_zone_name; TRUNCATE time_zone_transition; TRUNCATE time_zone_transition_type; TRUNCATE time_zone_leap_second'; " + STOP + "; " + DBUP + "; fi; "
            "rm -rf /srv/lab/zoneinfo /tmp/.z793; mkdir -p /srv/lab/zoneinfo /tmp/.z793; " + put('/tmp/.z793/src', ZSRC) + "; zic -d /srv/lab/zoneinfo /tmp/.z793/src; rm -rf /tmp/.z793")
T7_Q = "SELECT CONVERT_TZ(dt, 'UTC', 'Asia/Seoul') = dt + INTERVAL 9 HOUR AND CONVERT_TZ(dt, 'UTC', 'Asia/Kolkata') = dt + INTERVAL 330 MINUTE AND CONVERT_TZ(dt, 'Asia/Seoul', 'UTC') = dt - INTERVAL 9 HOUR FROM (SELECT TIMESTAMP('2026-03-01 15:00:00') + INTERVAL (%s MOD 100000) MINUTE AS dt) x"
b.nt('CONVERT_TZ 에 시간대 이름을 쓰면 결과가 전부 NULL 이다',
     "보고서 쿼리가 `SELECT CONVERT_TZ('2026-03-01 15:00:00', 'UTC', 'Asia/Seoul')` 처럼 **시간대 이름**으로 시각을 바꾸는데, 이 서버에서는 결과가 `NULL` 입니다. 오류도 경고도 없습니다. "
     "`+09:00` 같은 오프셋을 쓰는 것으로 피하지 말고, 이름(`Asia/Seoul`, `Asia/Kolkata`, `UTC`)으로 바꿀 수 있게 서버를 고치세요. 이 서버 이미지에는 운영체제 시간대 폴더(`/usr/share/zoneinfo`)가 없고, 필요한 시간대 자료 파일은 `/srv/lab/zoneinfo` 에 준비되어 있습니다.\n\n"
     "한 번 적재하면 서버를 다시 시작해도 계속 동작해야 하고, 같은 이름이 중복해서 들어가면 안 됩니다. 세션에서 `SET time_zone='Asia/Seoul'` 로 이름을 지정하는 것도 되어야 합니다.",
     'NULL 이 나오는 이유는 서버가 이름에 대응하는 규칙을 어디서 읽는지에 있습니다. 먼저 `mysql` 데이터베이스에서 이름이 들어 있어야 할 표에 지금 몇 행이 있는지 확인해 보세요. 표를 채워 주는 도구가 서버와 함께 설치되어 있으니, `mysql` 로 시작하는 실행 파일을 찾아 `--help` 를 읽어 보세요.',
     "mariadb -e \"SELECT CONVERT_TZ('2026-03-01 15:00:00','UTC','Asia/Seoul')\"        # NULL\n"
     "mariadb -e 'SELECT COUNT(*) FROM mysql.time_zone_name'                             # 0\n"
     "ls -R /srv/lab/zoneinfo\n"
     "mysql_tzinfo_to_sql /srv/lab/zoneinfo | mariadb mysql\n"
     "mariadb -e \"SELECT CONVERT_TZ('2026-03-01 15:00:00','UTC','Asia/Seoul'), CONVERT_TZ('2026-03-01 15:00:00','UTC','Asia/Kolkata')\"    # 2026-03-02 00:00:00, 2026-03-01 20:30:00\n"
     "mariadb -e \"SET time_zone='Asia/Seoul'; SELECT @@time_zone\"\n\n"
     "# 시간대 이름을 쓰려면 mysql 데이터베이스의 time_zone 표들에 이름과 규칙이 들어 있어야 하고, MariaDB 는 이 표를 스스로 채우지 않습니다. 비어 있으면 CONVERT_TZ 는 오류 없이 NULL 을 돌려줍니다. "
     "mysql_tzinfo_to_sql 이 시간대 폴더를 읽어 표를 채우는 SQL 을 만들어 주고(표를 비우고 다시 채우므로 여러 번 해도 중복되지 않습니다), 표는 디스크에 저장되어 재시작 뒤에도 남습니다. 오프셋(+09:00)은 표 없이 되지만 서머타임 규칙이 필요한 지역에는 쓸 수 없습니다.",
     T7_SETUP,
     [chk('시간대 이름으로 변환된다 (Asia/Seoul, Asia/Kolkata, UTC)', "t=$(date +%s%N); [ \"$(mariadb -N -e \"" + (T7_Q % "$t") + "\" 2>/dev/null)\" = 1 ]"),
      chk('세션 시간대를 이름으로 지정할 수 있다', "[ \"$(mariadb -N -e \"SET time_zone='Asia/Seoul'; SELECT TIMESTAMPDIFF(HOUR, UTC_TIMESTAMP(), NOW())\" 2>/dev/null)\" = 9 ]"),
      chk('이름이 중복 없이 들어 있다', "[ \"$(mariadb -N -e 'SELECT COUNT(*) >= 3 AND COUNT(*) = COUNT(DISTINCT name) FROM mysql.time_zone_name')\" = 1 ]")])

# ---------------------------------------------------------------- 8 객관식·빈칸·순서
b.choice('같은 설정이 두 파일에 다르게 있다: 재시작하면 어느 값일까',
         'Ubuntu 의 MariaDB 는 `/etc/mysql/mariadb.conf.d/` 폴더의 설정 파일을 모두 읽습니다. 이 서버에는 `50-server.cnf` 에 `max_connections = 500`, 나중에 누군가 만든 `99-tuning.cnf` 에 `max_connections = 150` 이 있습니다. '
         '어제 운영 중에는 `SET GLOBAL max_connections=300` 도 해 두었습니다. 오늘 서버를 재시작하면 `max_connections` 는 얼마가 될까요?',
         '설정 파일은 서버가 시작할 때만 읽힙니다. 시작할 때 파일을 어떤 순서로 읽는지, 같은 옵션이 여러 번 나오면 어떻게 되는지 생각해 보세요.',
         ['150: 이름순으로 나중에 읽는 파일의 값이 적용되고, SET GLOBAL 값은 재시작하면 사라진다',
          '500: 서버 기본 설정 파일인 50-server.cnf 의 값이 다른 파일보다 항상 우선해서 적용된다',
          '300: 가장 마지막에 사람이 직접 지정한 SET GLOBAL 값은 재시작 뒤에도 그대로 유지된다',
          '시작 실패: 같은 옵션이 두 파일에 서로 다른 값으로 있으면 서버가 충돌로 보고 시작을 거부한다'], 0,
         '이 서버에서 `50-server.cnf` 에 500, `99-tuning.cnf` 에 150 을 두고 `mariadbd --print-defaults` 를 보면 `--max_connections=500` 다음에 `--max_connections=150` 이 나오고, 서버는 나중 줄(150)을 씁니다. `SET GLOBAL` 로 300 을 만들어 둔 뒤 재시작해도 150 이 됐습니다. 같은 옵션이 여러 번 나와도 오류가 아닙니다. `SET GLOBAL` 은 실행 중인 서버의 메모리 값만 바꾸므로 재시작하면 사라집니다. '
         '그래서 설정 파일은 이름 순서를 알고 고쳐야 하고, 값이 어느 파일에서 오는지는 `grep -rn 옵션 /etc/mysql/` 로 찾습니다.')
b.fill('계정에 부여된 역할을 한눈에 보기', '`report` 로 접속한 상태에서, **이 계정이 부여받은 역할의 목록**(지금 세션에서 켜져 있지 않은 것까지 포함)을 보는 문장입니다. 빈칸에 알맞은 `information_schema` 표 이름을 고르세요.',
       '이름이 비슷한 표가 둘 있습니다. 하나는 지금 세션에서 켜져 있는 역할만 보여 줍니다.',
       "SELECT * FROM information_schema.{0};", ['APPLICABLE_ROLES', 'ENABLED_ROLES', 'USER_PRIVILEGES', 'SCHEMA_PRIVILEGES', 'TABLE_PRIVILEGES'], [0],
       '`APPLICABLE_ROLES` 는 현재 계정이 부여받은 역할을 보여 주고 `IS_DEFAULT` 열로 기본 역할 여부도 알려 줍니다. `ENABLED_ROLES` 는 지금 세션에서 실제로 켜진 역할만 보여 줘서 기본 역할이 아니면 나오지 않습니다. '
       '`USER_PRIVILEGES`·`SCHEMA_PRIVILEGES`·`TABLE_PRIVILEGES` 는 역할이 아니라 서버 전체·DB·표 단위로 가진 권한을 보여 줍니다.')
b.order('디스크가 찬 primary 에서 바이너리 로그를 안전하게 정리하는 순서',
        'primary 서버의 디스크가 거의 찼고 replica 가 하나 붙어 있습니다. 점검은 큰 범위에서 작은 범위로 좁혀 갑니다. 먼저 어느 디스크가 얼마나 찼는지 보고, 그 디스크 안에서 무엇이 공간을 쓰는지 찾습니다. '
        'replica 를 살피는 것은 원인이 바이너리 로그로 확인된 뒤이고, 지울 범위는 replica 가 어디까지 가져갔는지로 정하므로 지우기 전에 읽어 둡니다. 지운 직후에 효과를 확인하고, 재발 방지 설정은 급한 불이 꺼진 것을 확인한 뒤에 넣습니다. 올바른 순서로 놓으세요.',
        '한 단계의 결과가 다음 단계의 입력이 되는 곳을 찾아 보세요. 되돌릴 수 없는 단계가 어디인지도 생각해 보세요.',
        ['`df -h` 로 어느 디스크가 얼마나 찼는지 확인한다', '`PURGE BINARY LOGS TO` 로 그 파일보다 앞선 바이너리 로그만 지운다', '설정 파일에 `expire_logs_days` 를 넣어 다시 쌓이지 않게 한다',
         '`du` 로 데이터 폴더에서 가장 큰 것이 바이너리 로그임을 확인한다', 'replica 의 `SHOW SLAVE STATUS` 로 가져오고 있는 바이너리 로그 파일 이름을 읽는다', '`df -h` 로 공간이 실제로 돌아왔는지 확인한다'], [0, 3, 4, 1, 5, 2],
        '바이너리 로그는 replica 가 아직 가져가지 못한 파일을 지우면 복제가 `Could not find first log file` 오류로 멈추므로, 지우는 경계를 replica 의 `Master_Log_File` 로 정한 뒤에 지웁니다. 그 앞에 디스크 확인과 큰 파일 찾기가 있어야 원인이 로그인지 알 수 있고, 지운 뒤에는 `df` 로 실제로 공간이 돌아왔는지 봅니다(지운 파일을 서버가 열고 있으면 안 돌아올 수 있음). '
        '`expire_logs_days` 같은 보관 기간 설정은 앞으로 쌓이는 것을 막는 재발 방지라서 맨 마지막입니다.')

if __name__ == '__main__':
    preview(b)
