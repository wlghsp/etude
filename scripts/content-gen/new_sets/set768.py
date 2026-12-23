import sys, os, base64; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 768: MariaDB 운영 실습 4 (단원 20 "MariaDB 운영 기초" 의 실습 짝). 방향(사용자 결정): SQL 을 쓰는 연습이 아니라, 운영 중인 서버의 실제 상태를 읽고
# 개발자가 스스로 판단하는 일을 훈련한다. 모든 과제는 서버 상태(접속 차단·상태 카운터·변수·파일·세션 목록)나 실행마다 달라지는 자료에서 답이 나온다.
# 비교한 세트(데이터베이스 분야 터미널·퀴즈 전체 + 단원 20 퀴즈 + 형제 세트 set64x~set766):
#  - 503(Too many connections·락 대기 KILL), 513(폭주 세션 KILL QUERY·EXPLAIN·인덱스·슬로우 로그·에러 로그로 안 뜨는 서버·디스크·binlog PURGE·DATA_FREE), 514(서버가 안 뜬다 두 가지·복제가 멈췄다 상태 읽기),
#    558(ALTER 가 MDL 에서 멈춤·범인 트랜잭션 KILL), 559(상태 지표: Threads_connected·Aborted_connects·Slow_queries·버퍼 풀·Handler·가장 큰 표), 561(온라인 DDL·CSV·나눠 지우기), 634(버퍼 풀 크기·온라인 확장·flush 설정),
#    665(계정별 접속 수·max_statement_time·설정 영구화·read_only 점검 창), 707(변수 출처·일반 로그·sql_mode), 727(wait_timeout 끊김·MyISAM→InnoDB·로그 보관), 742·747·752·758(백업·인덱스·조회·데드락),
#    506·505·369(EXPLAIN·복합 인덱스·ANALYZE), 502(열린 트랜잭션 KILL), 564·562(replica 구성), 732(부모-자식 삭제 순서)
#  - 단원 20 퀴즈(158·332·402·403·507·524·559): 개념(PROCESSLIST·KILL·SET GLOBAL·EXPLAIN type·슬로우 로그 설정·binlog 형식·권한). 실습은 모두 다른 상황이다.
# 이 세트의 새 각도(해당 도구·상황을 DB 에서 질의해 확인했다. max_connect_errors / flush-hosts / Created_tmp / Threads_created / sort_buffer / REPAIR / MyISAM 깨짐 / 전역 읽기 잠금 어디에도 없음):
#  1 앱만 갑자기 접속이 거절된다(ERROR 1129 Host is blocked): 상태 확인 프로브가 만든 접속 오류가 쌓여 호스트가 차단됨. 한 번 푸는 것(flush-hosts)이 아니라 다시 막히지 않게 한도를 올리고 설정 파일에 남긴다 (503 은 접속 수 포화, 665 는 계정별 제한)
#  2 디스크 임시 테이블(Created_tmp_disk_tables): tmp_table_size 만 올려선 소용없다. 두 변수의 작은 쪽이 한도(559 는 상태 값 읽기만, 임시 테이블 상태는 어디에도 없음)
#  3 접속 스레드 재사용(Threads_created / thread_cache_size): 요청마다 접속하는 앱. 동시 접속 피크를 보고 캐시 크기를 정한다 (559 의 Threads_connected 는 지금 연결 수일 뿐)
#  4 접속당 메모리 합계: max_connections × (정렬·조인·읽기 버퍼) 로 최악의 메모리를 계산해, 비정상으로 큰 변수 하나만 찾아 고친다(기본값은 --help 로 확인). 접속 수는 줄이지 않는다 (634 는 버퍼 풀 하나, 707 은 변수 출처)
#  5 일부 표만 ERROR 126 (깨진 MyISAM 인덱스): 어느 표가 깨졌는지 점검 도구로 찾고 REPAIR 로 되살린다. 행·합계·인덱스를 모두 보존 (727 은 정상 표의 엔진 변환, 깨진 표 복구는 없음. 707 은 빈칸 하나)
#  6 서비스 전체 쓰기가 멈췄다: 백업 도구가 FLUSH TABLES WITH READ LOCK 을 쥔 채 멈춤. innodb_trx 에는 아무것도 보이지 않고(502·558 의 방법이 안 통한다) 정상 세션과 보고서 쿼리는 지켜야 한다
#  7 복제 지연이 어디서 생기나(샘플 SHOW SLAVE STATUS): 가져오는 쪽·적용하는 쪽·멈춤을 위치로 가려낸다. Seconds_Behind_Master 가 0 인데도 뒤처진 replica 가 있다 (514 는 멈춘 replica 의 오류 읽기, 562·564 는 구성)
# 객관식(History list length 가 계속 커질 때 가장 먼저 볼 것: 단원 퀴즈 87 의 undo 개념과 다른 운영 판단), 빈칸(정렬이 임시 파일로 넘어갈 때 늘어나는 상태 값),
# 순서(설정 변경을 위한 계획된 재시작: 665 의 SET GLOBAL 영구화 과제와 다르게 종료·시작 순서가 문제)

def put(path, text):
    return f"echo {base64.b64encode(text.encode()).decode()} | base64 -d > {path}"

b = SetBuilder(768, 'MariaDB 운영 실습 4: 갑자기 막힌 앱 접속, 디스크로 넘치는 임시 테이블, 새로 만들어지는 스레드, 접속당 메모리, 깨진 인덱스, 멈춘 백업의 읽기 잠금, 복제 지연의 위치',
               '운영 중인 MariaDB 에서 개발자가 판단해야 하는 일을 서버의 실제 상태를 읽으면서 연습합니다. 상태 확인 접속 때문에 앱의 접속이 차단된 서버, 임시 테이블이 디스크로 넘치는 보고서, 접속마다 스레드를 새로 만드는 서버, 접속 수만큼 곱해지는 메모리 설정, 일부 표만 깨진 서버, 백업 도구가 읽기 잠금을 쥔 채 멈춘 서버, 복제 상태 출력에서 지연이 어디서 생기는지를 다룹니다. 정답은 SQL 문법이 아니라 상태 값과 설정을 읽고 내리는 판단입니다.',
               'linux-db', '데이터베이스', 20, 90, '🩺',
               [{"title": "max_connect_errors", "url": "https://mariadb.com/kb/en/server-system-variables/#max_connect_errors"}, {"title": "Server Status Variables", "url": "https://mariadb.com/kb/en/server-status-variables/"},
                {"title": "REPAIR TABLE", "url": "https://mariadb.com/kb/en/repair-table/"}, {"title": "FLUSH TABLES WITH READ LOCK", "url": "https://mariadb.com/kb/en/flush/"},
                {"title": "SHOW REPLICA STATUS", "url": "https://mariadb.com/kb/en/show-replica-status/"}], 768)

# ---------------------------------------------------------------- 1 접속 차단: 상태 확인 프로브
APP_PING = "#!/bin/sh\n# 앱이 쓰는 접속 확인 (서버 IP 로 TCP 접속)\nexec mariadb -uapp -pApp_pw_7 -h\"$(hostname -i | awk '{print $1}')\" --connect-timeout=3 -e 'SELECT 1 AS ok'\n"
PROBE = "#!/bin/sh\n# 로드밸런서의 상태 확인: 3306 포트에 접속했다가 아무 말 없이 끊는다 (1초마다)\nIP=$(hostname -i | awk '{print $1}')\nwhile :; do nc -N -w2 \"$IP\" 3306 </dev/null >/dev/null 2>&1; sleep 1; done\n"
T1_SETUP = ("mkdir -p /srv/lab; printf '[mysqld]\\nbind-address=0.0.0.0\\nmax_connect_errors=5\\n' > /etc/mysql/mariadb.conf.d/60-hardening.cnf; " + DBUP + "; "
            "mariadb -e \"CREATE USER 'app'@'%' IDENTIFIED BY 'App_pw_7'\"; " + put('/srv/lab/app_ping.sh', APP_PING) + "; " + put('/srv/lab/lb_probe.sh', PROBE) + "; "
            "setsid sh /srv/lab/lb_probe.sh </dev/null >/dev/null 2>&1 & "
            "for i in $(seq 1 80); do [ \"$(mariadb -N -e \"SHOW GLOBAL STATUS LIKE 'Aborted_connects'\" | awk '{print $2}')\" -ge 7 ] && break; sleep 0.5; done")
IPV = 'IP=$(hostname -i | awk \'{print $1}\'); '
APPC = 'mariadb -uapp -pApp_pw_7 -h"$IP" --connect-timeout=3'
b.nt('앱 서버만 DB 에 접속하지 못한다: ERROR 1129',
     "아침부터 앱 서버에서 DB 접속이 전부 거절됩니다. `sh /srv/lab/app_ping.sh` (앱과 같은 방식으로 서버 IP 에 접속) 를 실행해 보면 오류가 납니다. DB 서버 자체는 멀쩡하고 이 서버 안에서 `root` 로 접속하는 것은 잘 됩니다.\n\n"
     "이 서버 앞에는 로드밸런서가 있고, 로드밸런서는 서버가 살아 있는지 **1초마다 3306 포트에 접속했다가 로그인 없이 바로 끊는** 상태 확인을 합니다(`/srv/lab/lb_probe.sh` 가 그 모습을 흉내 내고 있고, 로드밸런서는 우리가 끌 수 없습니다). "
     "앱이 다시 접속되게 하되, **같은 일이 계속 되풀이되지 않도록** 서버를 고치세요. 서버를 다시 시작해도 같은 동작이어야 합니다. 앱 접속은 `app` 계정, 서버 IP 입니다.",
     '오류 메시지가 무엇을 알려 주는지 끝까지 읽어 보세요. 한 번 풀어 주는 것과 다시 막히지 않게 하는 것은 다릅니다. 막는 기준이 되는 설정이 어디에 적혀 있는지 설정 폴더 전체에서 찾아 보세요.',
     "sh /srv/lab/app_ping.sh   # ERROR 1129: Host '...' is blocked because of many connection errors\n"
     "grep -rn max_connect_errors /etc/mysql/\n"
     "sed -i 's/^max_connect_errors.*/max_connect_errors=100000/' /etc/mysql/mariadb.conf.d/60-hardening.cnf\n"
     "mariadb -e \"SET GLOBAL max_connect_errors=100000\"\n"
     "mariadb-admin flush-hosts\n"
     "sh /srv/lab/app_ping.sh\n\n"
     "# 로드밸런서 상태 확인은 로그인 전에 끊기는 접속 오류로 세어집니다. 한도(max_connect_errors)를 넘으면 그 IP 를 통째로 차단하는데, 앱도 같은 IP 에서 오므로 함께 막힙니다. flush-hosts 만 하면 상태 확인 접속 오류가 다시 쌓이는 대로 또 막힙니다.\n# 채점 기준(125 이상): 상태 확인이 1초마다 오므로, 앱이 접속에 성공해 오류 횟수가 0 으로 돌아가기 전까지 최소 두 분(120번) 연달아 와도 버텨야 합니다. 보통 100000 처럼 아주 크게 잡습니다. 값 0 은 '끔'이 아니라 1 로 보정됩니다(오히려 더 쉽게 막힘).\n# 다른 정당한 방법: host_cache_size=0 (설정 파일 + SET GLOBAL + flush-hosts). 호스트 캐시를 끄면 오류를 세지 않아 차단이 없어지지만, 호스트 이름 해석 결과 캐시도 함께 사라져 이름 해석을 쓰는 서버는 접속마다 다시 조회합니다. 한도를 크게 올리는 쪽이 부작용이 적습니다.",
     T1_SETUP,
     [chk('앱 계정이 서버 IP 로 접속된다', IPV + APPC + " -N -e 'select 1' 2>/dev/null | grep -qx 1"),
      chk('상태 확인 접속이 연달아 쌓여도 앱은 막히지 않는다',
          IPV + APPC + " -e 'select 1' >/dev/null 2>&1 || exit 1; i=0; while [ $i -lt 120 ]; do nc -N -w2 \"$IP\" 3306 </dev/null >/dev/null 2>&1; i=$((i+1)); done; " + APPC + " -e 'select 1' >/dev/null 2>&1"),
      chk('재시작한 뒤에도 같은 동작이 되도록 설정 파일에 남아 있다',
          "v=$(mariadbd --print-defaults 2>/dev/null | tr ' ' '\\n' | grep -E '^--max[-_]connect[-_]errors=' | tail -1 | cut -d= -f2); h=$(mariadbd --print-defaults 2>/dev/null | tr ' ' '\\n' | grep -E '^--host[-_]cache[-_]size=' | tail -1 | cut -d= -f2); { [ -n \"$v\" ] && [ \"$v\" -ge 125 ]; } || [ \"${h:-x}\" = 0 ]")])

# ---------------------------------------------------------------- 2 디스크 임시 테이블
T2_QUERY = "SELECT cust, COUNT(*) AS n, SUM(amount) AS total FROM events GROUP BY cust ORDER BY total DESC, cust LIMIT 5;\n"
T2_SETUP = (DBUP + "; mkdir -p /srv/lab; mariadb -e \"DROP DATABASE IF EXISTS rpt; CREATE DATABASE rpt; USE rpt; CREATE TABLE events (id INT AUTO_INCREMENT PRIMARY KEY, cust INT NOT NULL, amount INT NOT NULL, note VARCHAR(30)) ENGINE=InnoDB; "
            "INSERT INTO events (cust, amount, note) SELECT seq % 45000, seq % 977, CONCAT('n', seq % 13) FROM seq_1_to_150000; "
            "SET GLOBAL tmp_table_size=268435456; SET GLOBAL max_heap_table_size=1048576;\"; " + put('/srv/lab/report.sql', T2_QUERY))
T2_RUN = "mariadb -N rpt -e \"" + T2_QUERY.strip() + "\""
T2_DISK = "mariadb -N -e \"SHOW GLOBAL STATUS LIKE 'Created_tmp_disk_tables'\" | awk '{print $2}'"
b.nt('월말 보고서가 돌 때마다 서버가 느려진다',
     "월말 보고서 쿼리(`/srv/lab/report.sql`, `rpt` 데이터베이스)가 돌 때마다 서버가 **임시 테이블을 메모리가 아니라 디스크에 만들어** 느려진다는 제보입니다.\n\n"
     "지금 돌아가는 서버(재시작 없이)를 고쳐서, **쿼리는 그대로 두고** 이 보고서가 디스크 임시 테이블을 만들지 않고 끝나게 하세요. 접속이 많은 서버라서 한 접속이 쓸 수 있는 임시 테이블 한도를 무한정 키울 수는 없습니다(**128MB 이하**).",
     '임시 테이블은 먼저 메모리에 만들다가 한도를 넘으면 디스크로 옮겨 갑니다. 서버 상태 값에서 임시 테이블과 관련된 항목을 찾아 보고, 한도를 정하는 변수가 하나뿐인지 확인해 보세요.',
     "mariadb -e \"SHOW GLOBAL STATUS LIKE 'Created_tmp%'; SHOW VARIABLES LIKE '%table_size'\"   # tmp_table_size 는 256M 인데 max_heap_table_size 가 1M\n"
     "mariadb -e \"SET GLOBAL max_heap_table_size=33554432\"\n"
     "mariadb -N rpt < /srv/lab/report.sql\n"
     "mariadb -e \"SHOW GLOBAL STATUS LIKE 'Created_tmp_disk_tables'\"   # 더 늘지 않는다\n\n"
     "# 메모리 임시 테이블의 한도는 tmp_table_size 와 max_heap_table_size 중 작은 쪽입니다. 한쪽만 올리면 소용이 없습니다.",
     T2_SETUP,
     [chk('보고서 쿼리가 디스크 임시 테이블 없이 끝난다',
          "a=$(" + T2_DISK + "); " + T2_RUN + " > /srv/lab/.chk.out 2>/dev/null || exit 1; z=$(" + T2_DISK + "); rm -f /srv/lab/.chk.out; [ \"$z\" -eq \"$a\" ]"),
      chk('결과 5행이 그대로 나온다', T2_RUN + " 2>/dev/null | awk 'END{exit !(NR==5)}'"),
      chk('임시 테이블 한도가 서버 하나에 감당할 수준이다', "[ \"$(mariadb -N -e 'SELECT LEAST(@@global.tmp_table_size, @@global.max_heap_table_size) BETWEEN 1 AND 134217728')\" -eq 1 ]")])

# ---------------------------------------------------------------- 3 스레드 재사용
T3_SETUP = (DBUP + "; mariadb -e \"SET GLOBAL thread_cache_size=0\"; p=''; i=0; while [ $i -lt 24 ]; do mariadb -e 'select sleep(1)' >/dev/null 2>&1 & p=\"$p $!\"; i=$((i+1)); done; wait $p; "
            "j=0; while [ $j -lt 100 ]; do mariadb -e 'select 1' >/dev/null 2>&1; j=$((j+1)); done")
T3_WAVE = "w() { i=0; q=''; while [ $i -lt 24 ]; do mariadb -e 'select sleep(0.5)' >/dev/null 2>&1 & q=\"$q $!\"; i=$((i+1)); done; wait $q; }; "
T3_CNT = "mariadb -N -e \"SHOW GLOBAL STATUS LIKE 'Threads_created'\" | awk '{print $2}'"
b.nt('접속이 몰릴 때마다 서버 CPU 가 튄다',
     "연결 풀이 없는 오래된 서비스가 요청마다 DB 접속을 새로 열고 닫습니다. 서버 CPU 의 꽤 많은 부분이 접속을 맺고 끊는 데 쓰이는 것 같다는 의심이 있습니다. 서버의 상태 값을 읽어서 **접속이 올 때마다 스레드가 새로 만들어지는지** 확인하고, "
     "접속이 끝난 스레드를 서버가 보관했다가 **다음 접속이 재사용하게** 지금 돌아가는 서버(재시작 없이)를 고치세요.\n\n"
     "이 서비스는 평소에도 한꺼번에 몰려 접속하며, 그 최고치(서버가 켜진 뒤 가장 많이 맺었던 연결 수)만큼 몰려와도 새 스레드를 거의 만들지 않아야 합니다. 보관 개수는 필요 이상으로 크게 잡지 마세요(1000 이하).",
     '새 접속이 몇 번이나 있었는지와 그중 스레드를 새로 만든 횟수를 비교해 보세요. 몇 개를 보관해 둘지 정하는 설정은 서버가 켜진 뒤 가장 많이 맺었던 연결 수를 참고하면 됩니다.',
     "mariadb -e \"SHOW GLOBAL STATUS WHERE variable_name IN ('Connections','Threads_created','Max_used_connections')\"   # Threads_created 가 Connections 와 거의 같다\n"
     "mariadb -e \"SELECT @@thread_cache_size\"   # 0\n"
     "mariadb -e \"SET GLOBAL thread_cache_size=64\"\n\n"
     "# 보관 개수는 Max_used_connections(여기서는 24) 이상으로, 너무 크지 않게 잡습니다.",
     T3_SETUP,
     [chk('몰려 들어오는 접속이 새 스레드를 거의 만들지 않는다',
          T3_WAVE + "w; sleep 0.3; a=$(" + T3_CNT + "); w; b=$(" + T3_CNT + "); [ $((b - a)) -le 4 ]"),
      chk('보관 개수가 터무니없이 크지 않다', "[ \"$(mariadb -N -e 'SELECT @@global.thread_cache_size BETWEEN 1 AND 1000')\" -eq 1 ]")])

# ---------------------------------------------------------------- 4 접속당 메모리
T4_SETUP = (DBUP + "; mariadb -e \"SET GLOBAL max_connections=300\"; r=$(( $(date +%s) % 3 )); "
            "case $r in 0) mariadb -e 'SET GLOBAL sort_buffer_size=67108864';; 1) mariadb -e 'SET GLOBAL join_buffer_size=50331648';; *) mariadb -e 'SET GLOBAL read_rnd_buffer_size=33554432';; esac")
T4_SUM = "@@global.innodb_buffer_pool_size + @@global.max_connections * (@@global.sort_buffer_size + @@global.join_buffer_size + @@global.read_buffer_size + @@global.read_rnd_buffer_size)"
b.nt('서버 메모리가 모자란다: 접속 수만큼 곱해지는 설정',
     "DB 서버 메모리가 모자라 운영체제가 서버를 강제로 종료한 적이 있습니다. 이 서버에서 DB 에 쓸 수 있는 메모리는 **1GB(1024MB)** 입니다. 최악의 경우에 필요한 메모리를 다음처럼 계산합니다.\n\n"
     "`innodb_buffer_pool_size + max_connections × (sort_buffer_size + join_buffer_size + read_buffer_size + read_rnd_buffer_size)`\n\n"
     "지금 돌아가는 서버(재시작 없이)의 이 값이 1GB 안에 들게 고치세요. 앱은 접속을 최대 300개까지 쓰므로 `max_connections` 는 줄일 수 없고, 버퍼 풀(128MB)도 그대로 둡니다. "
     "접속마다 따로 잡히는 버퍼 설정 중에 **누군가 실수로 바꿔 둔 값**이 있습니다. 고쳐야 할 값만 고치고, 정상인 값은 건드리지 마세요.",
     '네 값을 서버의 기본값과 견주어 보세요. 기본값은 서버를 띄우지 않고도 도움말 출력으로 볼 수 있습니다. 비정상인 값 하나만 기본값 근처로 돌리면 됩니다.',
     "mariadb -e \"SELECT @@sort_buffer_size, @@join_buffer_size, @@read_buffer_size, @@read_rnd_buffer_size\"\n"
     "mariadbd --no-defaults --verbose --help 2>/dev/null | grep -E '^(sort|join|read|read-rnd)-buffer-size '   # 기본값: 2M, 256K, 128K, 256K\n"
     "# 기본값과 달리 유난히 큰 하나가 비정상이다. 그 하나만 기본값으로 돌린다 (정상인 값은 같은 값으로 다시 설정해도 그대로다)\n"
     "mariadb -e \"SET GLOBAL sort_buffer_size=2097152; SET GLOBAL join_buffer_size=262144; SET GLOBAL read_rnd_buffer_size=262144\"\n"
     "mariadb -N -e \"SELECT @@global.innodb_buffer_pool_size + @@global.max_connections * (@@global.sort_buffer_size + @@global.join_buffer_size + @@global.read_buffer_size + @@global.read_rnd_buffer_size)\"",
     T4_SETUP,
     [chk('최악의 경우의 메모리 합계가 1GB 안에 든다', "[ \"$(mariadb -N -e 'SELECT " + T4_SUM + " <= 1073741824')\" -eq 1 ]"),
      chk('접속 한도와 버퍼 풀은 그대로다', "[ \"$(mariadb -N -e 'SELECT @@global.max_connections >= 300 AND @@global.innodb_buffer_pool_size = 134217728')\" -eq 1 ]"),
      chk('비정상인 하나만 고쳤다', "[ \"$(mariadb -N -e 'SELECT (@@global.sort_buffer_size <> 2097152) + (@@global.join_buffer_size <> 262144) + (@@global.read_buffer_size <> 131072) + (@@global.read_rnd_buffer_size <> 262144) <= 1 AND LEAST(@@global.sort_buffer_size, @@global.join_buffer_size, @@global.read_buffer_size, @@global.read_rnd_buffer_size) >= 32768')\" -eq 1 ]")])

# ---------------------------------------------------------------- 5 깨진 MyISAM 인덱스
YEARS = [(2019, 2000), (2020, 2300), (2021, 2600)]
def ordtab(db, name, n):
    return (f"CREATE TABLE {db}.{name} (id INT PRIMARY KEY, cust INT NOT NULL, note VARCHAR(24), KEY idx_cust (cust)) ENGINE=MyISAM; "
            f"INSERT INTO {db}.{name} SELECT seq, seq % 317, CONCAT('o', seq * 7 % 1000) FROM seq_1_to_{n}; ")
T5_SETUP = ("printf '[mysqld]\\nmyisam_recover_options=OFF\\n' > /etc/mysql/mariadb.conf.d/60-myisam.cnf; " + DBUP + "; mariadb -e \"DROP DATABASE IF EXISTS legacy; CREATE DATABASE legacy; USE legacy; CREATE TABLE customers (id INT PRIMARY KEY, name VARCHAR(20)) ENGINE=InnoDB; INSERT INTO customers VALUES (1,'kim'),(2,'lee'); "
            + ''.join(ordtab('legacy', f'orders_{y}', n).replace('legacy.', '') for y, n in YEARS) + "FLUSH TABLES;\"; "
            "r=$(( $(date +%s) % 3 )); k=0; for y in 2019 2020 2021; do if [ $k -ne $r ]; then dd if=/dev/zero of=/var/lib/mysql/legacy/orders_$y.MYI bs=1 seek=3000 count=3000 conv=notrunc 2>/dev/null; fi; k=$((k+1)); done")
T5_REF = "DROP DATABASE IF EXISTS chk_ref; CREATE DATABASE chk_ref; USE chk_ref; " + ''.join(ordtab('chk_ref', f'r{y}', n).replace('ENGINE=MyISAM', 'ENGINE=InnoDB') for y, n in YEARS)
T5_YEARS = 'for y in 2019 2020 2021; do '
b.nt('주문 조회가 가끔 ERROR 126 으로 실패한다',
     "구형 주문 시스템(`legacy` 데이터베이스)에서 연도별 주문 표 `orders_2019`·`orders_2020`·`orders_2021` 을 조회하다 보면 어떤 때는 잘 되고 어떤 때는 `ERROR 126 (HY000): Index for table './legacy/orders_….MYI' is corrupt; try to repair it` 가 납니다. "
     "어느 표가 문제인지 모르는 상태입니다(`customers` 표는 다른 저장 엔진이라 무관합니다).\n\n"
     "**깨진 표를 모두 찾아서 되살리세요.** 되살린 표는 행이 하나도 빠지거나 바뀌지 않아야 하고(비우고 다시 넣는 방식은 안 됩니다), 원래 있던 인덱스도 모두 쓸 수 있어야 합니다.",
     '어느 표가 깨졌는지 서버가 점검해 주는 도구와 명령이 있습니다. 그 결과 메시지가 고치는 명령을 알려 주기도 합니다. 고친 뒤에는 행 수와 인덱스를 직접 확인해 보세요.',
     "mariadb-check legacy        # 깨진 표 찾기 (또는 CHECK TABLE legacy.orders_2019 ...)\n"
     "for t in orders_2019 orders_2020 orders_2021; do mariadb -e \"REPAIR TABLE legacy.$t\"; done\n"
     "mariadb-check legacy        # 모두 OK\n"
     "mariadb -e \"SELECT COUNT(*) FROM legacy.orders_2020 WHERE id=1500\"\n\n"
     "# 10.6 의 myisam_recover_options 기본값은 BACKUP,QUICK 라 실제 서버는 표를 열 때 자동 복구를 시도합니다(이 실습은 그것을 꺼 두었습니다). 그리고 ALTER TABLE ... ENGINE=InnoDB 로 바꾸는 것도 허용되는 방법입니다(행은 데이터 파일에서 읽습니다).\n# MyISAM 은 행이 든 .MYD 파일과 인덱스 .MYI 파일이 따로 있어서 인덱스가 깨져도 행은 남아 있고, REPAIR TABLE 이 .MYD 로 인덱스를 다시 만듭니다. 운영에서는 고치기 전에 두 파일을 복사해 둡니다.",
     T5_SETUP,
     [chk('세 표 모두 점검을 통과한다',
          T5_YEARS + "mariadb -N -e \"CHECK TABLE legacy.orders_$y\" 2>/dev/null | awk '$3==\"status\"&&$4==\"OK\"{g=1} $3==\"error\"||$3==\"Error\"{b=1} END{exit !(g&&!b)}' || exit 1; done"),
      chk('행이 빠지거나 바뀌지 않았다',
          "mariadb -e \"" + T5_REF + "\" >/dev/null 2>&1; r=0; " + T5_YEARS + "s1=$(mariadb -N -e \"SELECT COUNT(*),SUM(id),SUM(cust),SUM(CRC32(note)) FROM legacy.orders_$y\" 2>/dev/null); "
          "s2=$(mariadb -N -e \"SELECT COUNT(*),SUM(id),SUM(cust),SUM(CRC32(note)) FROM chk_ref.r$y\" 2>/dev/null); [ -n \"$s1\" ] && [ \"$s1\" = \"$s2\" ] || r=1; done; mariadb -e 'DROP DATABASE IF EXISTS chk_ref' >/dev/null 2>&1; exit $r"),
      chk('두 인덱스로 모든 행을 읽을 수 있다',
          T5_YEARS + "mariadb -N -e \"SELECT COUNT(*) FROM legacy.orders_$y FORCE INDEX (PRIMARY) WHERE id > 0; SELECT COUNT(*) FROM legacy.orders_$y FORCE INDEX (idx_cust) WHERE cust >= 0\" >/dev/null 2>&1 || exit 1; done")])

# ---------------------------------------------------------------- 6 전역 읽기 잠금
def bg(cmd): return "setsid sh -c '" + cmd + "' </dev/null >/dev/null 2>&1 &"
T6_SETUP = (DBUP + "; mariadb -e \"DROP DATABASE IF EXISTS shop; CREATE DATABASE shop; CREATE TABLE shop.orders (id INT AUTO_INCREMENT PRIMARY KEY, note VARCHAR(20)) ENGINE=InnoDB; INSERT INTO shop.orders (note) VALUES ('a'),('b'); "
            "CREATE USER 'web'@'localhost' IDENTIFIED BY 'Web_pw_3'; GRANT SELECT, INSERT, UPDATE ON shop.* TO 'web'@'localhost'; "
            "CREATE USER 'report'@'localhost' IDENTIFIED BY 'Rpt_pw_9'; GRANT SELECT ON shop.* TO 'report'@'localhost'; "
            "CREATE USER 'nightly_dump'@'localhost' IDENTIFIED BY 'Dump_pw_5'; GRANT SELECT, RELOAD, LOCK TABLES ON *.* TO 'nightly_dump'@'localhost';\"; "
            + bg("(echo \"SELECT 1;\"; sleep 7200) | mariadb -uweb -pWeb_pw_3 shop") + " " + bg("(echo \"SELECT 1;\"; sleep 7200) | mariadb -uweb -pWeb_pw_3 shop") + " " + bg("(echo \"SELECT 1;\"; sleep 7200) | mariadb -uweb -pWeb_pw_3 shop") + " "
            + bg("mariadb -ureport -pRpt_pw_9 shop -e \"SELECT SLEEP(7200)\"") + " sleep 1; "
            + bg("(echo \"FLUSH TABLES WITH READ LOCK;\"; sleep 7200) | mariadb -unightly_dump -pDump_pw_5") + " sleep 1; "
            + bg("mariadb -uweb -pWeb_pw_3 shop -e \"INSERT INTO shop.orders (note) VALUES (\\\"w1\\\")\"") + " " + bg("mariadb -uweb -pWeb_pw_3 shop -e \"INSERT INTO shop.orders (note) VALUES (\\\"w2\\\")\"") + " "
            "for i in $(seq 1 40); do [ \"$(mariadb -N -e \"SELECT COUNT(*) FROM information_schema.processlist WHERE state LIKE 'Waiting for%lock'\")\" -ge 2 ] && break; sleep 0.5; done")
b.nt('서비스의 쓰기가 전부 멈췄다: 읽기는 되는데 저장이 안 된다',
     "서비스에서 주문 저장이 모두 멈췄습니다. 조회(`SELECT`)는 잘 되는데 `INSERT` 만 하염없이 기다립니다. 서버(root)에서 `shop` 데이터베이스를 확인해 보세요. 어젯밤 야간 백업이 도는 시간대에 문제가 시작되었습니다.\n\n"
     "**쓰기가 다시 들어가게 풀되**, 서비스가 쓰는 `web` 계정의 정상 접속 세션(3개)과 `report` 계정의 보고서 쿼리는 끊지 마세요. 서버를 재시작하면 안 됩니다.",
     '기다리는 세션이 무엇을 기다리는지 목록의 State 열에 적혀 있습니다. 락을 쥔 쪽이 열린 트랜잭션 목록에 보이지 않을 수도 있습니다. 누가 쥐고 있는지는 세션 목록에서 계정, 시간, 상태로 가려내 보세요.',
     "mariadb -e \"SELECT id, user, command, time, state, LEFT(info, 40) FROM information_schema.processlist\"   # INSERT 들이 'Waiting for backup lock' (10.6 에서 실측)\n"
     "mariadb -e \"SELECT * FROM information_schema.innodb_trx\"   # 비어 있다: 트랜잭션이 아니라 읽기 잠금이다\n"
     "mariadb -N -e \"SELECT id FROM information_schema.processlist WHERE user='nightly_dump'\" | while read i; do mariadb -e \"KILL $i\"; done\n\n"
     "# 백업 도구가 FLUSH TABLES WITH READ LOCK 을 건 채 멈췄고, 10.6 에서는 뒤에 온 INSERT 의 State 가 'Waiting for backup lock' 으로 보입니다. 이 잠금은 그 세션이 끝나야 풀립니다(UNLOCK TABLES 는 같은 세션에서만 됩니다). 기다리던 INSERT 를 KILL 해서는 풀리지 않습니다.",
     T6_SETUP,
     [chk('막혔던 쓰기가 다시 들어간다',
          "timeout 8 mariadb -e \"SET SESSION lock_wait_timeout=2; INSERT INTO shop.orders (note) VALUES ('chk')\" >/dev/null 2>&1 || exit 1; mariadb -e \"DELETE FROM shop.orders WHERE note='chk'\" >/dev/null 2>&1; exit 0"),
      chk('멈춘 백업 계정의 세션이 정리되었다', "[ \"$(mariadb -N -e \"SELECT COUNT(*) FROM information_schema.processlist WHERE user='nightly_dump'\")\" = 0 ]"),
      chk('정상 서비스 세션과 보고서 쿼리는 그대로 살아 있다',
          "[ \"$(mariadb -N -e \"SELECT COUNT(*) FROM information_schema.processlist WHERE user='web' AND command='Sleep'\")\" -ge 3 ] && [ \"$(mariadb -N -e \"SELECT COUNT(*) FROM information_schema.processlist WHERE user='report' AND info LIKE 'SELECT SLEEP%'\")\" -ge 1 ]")])

# ---------------------------------------------------------------- 7 복제 지연
T7_GEN = r'''#!/bin/sh
nn=$(date +%N | sed 's/^0*//'); nn=${nn:-7}
k=$((nn % 4)); P=$((700000000 + nn % 90000000)); F=mysql-bin.000412
mkdir -p /srv/lab/replicas
cat > /srv/lab/primary.txt <<EOF
*************************** 1. row ***************************
            File: $F
        Position: $P
    Binlog_Do_DB:
Binlog_Ignore_DB:
EOF
mk() {
  case $2 in
    ok)      rd=$((P - 100 - nn % 700)); ex=$((rd - nn % 300)); sb=0; sq=Yes; ioS='Waiting for master to send event'; sqS='Slave has read all relay log; waiting for more updates'; en=0; er='';;
    io)      rd=$((P - 30000000 - nn % 9000000)); ex=$rd; sb=0; sq=Yes; ioS='Waiting for master to send event'; sqS='Slave has read all relay log; waiting for more updates'; en=0; er='';;
    sql)     rd=$((P - 50 - nn % 900)); ex=$((rd - 40000000 - nn % 9000000)); sb=$((1800 + nn % 1500)); sq=Yes; ioS='Waiting for master to send event'; sqS='Delete_rows_log_event::find_row(-1)'; en=0; er='';;
    stopped) rd=$((P - 200 - nn % 100)); ex=$((rd - 3000000 - nn % 900000)); sb=NULL; sq=No; ioS='Waiting for master to send event'; sqS=''; en=1062; er="Could not execute Write_rows_v1 event on table shop.orders; Duplicate entry '51239' for key 'PRIMARY', Error_code: 1062; handler error HA_ERR_FOUND_DUPP_KEY; the event's master log $F, end_log_pos $((ex + 190))";;
  esac
  cat > /srv/lab/replicas/$1.txt <<EOF
*************************** 1. row ***************************
                Slave_IO_State: $ioS
                   Master_Host: 192.0.2.10
                   Master_User: repl
                   Master_Port: 3306
                 Connect_Retry: 60
               Master_Log_File: $F
           Read_Master_Log_Pos: $rd
                Relay_Log_File: mysqld-relay-bin.000031
                 Relay_Log_Pos: $((ex % 900000000 + 4))
         Relay_Master_Log_File: $F
              Slave_IO_Running: Yes
             Slave_SQL_Running: $sq
               Replicate_Do_DB: 
           Replicate_Ignore_DB: 
            Replicate_Do_Table: 
        Replicate_Ignore_Table: 
       Replicate_Wild_Do_Table: 
   Replicate_Wild_Ignore_Table: 
                    Last_Errno: $en
                    Last_Error: $er
                  Skip_Counter: 0
           Exec_Master_Log_Pos: $ex
               Relay_Log_Space: $((rd - ex + 1200))
               Until_Condition: None
                Until_Log_File: 
                 Until_Log_Pos: 0
            Master_SSL_Allowed: No
            Master_SSL_CA_File: 
            Master_SSL_CA_Path: 
               Master_SSL_Cert: 
             Master_SSL_Cipher: 
                Master_SSL_Key: 
         Seconds_Behind_Master: $sb
 Master_SSL_Verify_Server_Cert: No
                 Last_IO_Errno: 0
                 Last_IO_Error: 
                Last_SQL_Errno: $en
                Last_SQL_Error: $er
   Replicate_Ignore_Server_Ids: 
              Master_Server_Id: 1
                Master_SSL_Crl: 
            Master_SSL_Crlpath: 
                    Using_Gtid: Slave_Pos
                   Gtid_IO_Pos: 0-1-48211
       Replicate_Do_Domain_Ids: 
   Replicate_Ignore_Domain_Ids: 
                 Parallel_Mode: optimistic
                     SQL_Delay: 0
           SQL_Remaining_Delay: NULL
       Slave_SQL_Running_State: $sqS
              Slave_DDL_Groups: 0
Slave_Non_Transactional_Groups: 0
    Slave_Transactional_Groups: 0
EOF
}
i=1
for n in db-r1 db-r2 db-r3 db-r4; do
  case $(( (i - 1 + k) % 4 )) in 0) role=ok;; 1) role=io;; 2) role=sql;; *) role=stopped;; esac
  mk $n $role; i=$((i + 1))
done
(cd /srv/lab/replicas && md5sum *.txt > /srv/lab/.sum)
'''
T7_SETUP = put('/tmp/.gen768.sh', T7_GEN) + "; sh /tmp/.gen768.sh; rm -f /tmp/.gen768.sh"
T7_EXP = ("P=$(awk '/Position:/{print $2}' /srv/lab/primary.txt); for f in /srv/lab/replicas/*.txt; do n=$(basename $f .txt); "
          "awk -v n=$n -v P=$P '/Slave_IO_Running:/{io=$2} /Slave_SQL_Running:/{sq=$2} /Read_Master_Log_Pos:/{rd=$2} /Exec_Master_Log_Pos:/{ex=$2} "
          "END{r=\"ok\"; if(io!=\"Yes\"||sq!=\"Yes\") r=\"stopped\"; else if(P-rd>=1000000) r=\"io\"; else if(rd-ex>=1000000) r=\"sql\"; printf \"%s %s %d\\n\", n, r, rd-ex}' $f; done")
T7_UNTOUCHED = "cd /srv/lab/replicas && md5sum -c --quiet /srv/lab/.sum >/dev/null 2>&1"
b.nt('복제 지연이 어디서 생기나: 네 replica 의 상태 출력 읽기',
     "primary 서버 하나에 replica 네 대(`db-r1` ~ `db-r4`)가 붙어 있습니다. 모니터링에서 \"복제 지연\" 경보가 떴고, 각 replica 에서 뽑아 둔 `SHOW SLAVE STATUS\\G` 출력이 `/srv/lab/replicas/` 에, primary 의 `SHOW MASTER STATUS\\G` 출력이 `/srv/lab/primary.txt` 에 있습니다(파일은 고치지 마세요).\n\n"
     "1. 각 replica 를 아래 넷 중 하나로 분류해 `/srv/lab/diag.txt` 에 **한 줄에 하나**, `이름 분류` 형식(예: `db-r9 ok`)으로 쓰세요.\n"
     "   - `ok`: 거의 따라잡고 있다 / `io`: primary 의 변경을 **가져오는 쪽**이 뒤처져 있다 / `sql`: 가져오기는 됐지만 **적용하는 쪽**이 뒤처져 있다 / `stopped`: 복제 스레드가 멈췄다\n"
     "   (거의 따라잡았다는 기준은 두 위치의 차이가 1,000,000 바이트 미만입니다.)\n"
     "2. `sql` 인 replica 가 가져와 두고 **아직 적용하지 못한 binlog 바이트 수**를 숫자만 `/srv/lab/behind.txt` 에 쓰세요.",
     '"몇 초 늦었는가" 한 가지 값만 믿으면 속을 수 있습니다. 가져온 위치와 적용한 위치를 primary 의 현재 위치와 견주어 보세요. 스레드가 돌고 있는지는 별도의 항목입니다.',
     "# primary 의 현재 위치와 각 replica 의 Read_Master_Log_Pos(가져온 곳), Exec_Master_Log_Pos(적용한 곳), 두 스레드의 Running 여부를 견준다\n"
     "grep Position /srv/lab/primary.txt\n"
     "grep -E 'Slave_(IO|SQL)_Running:|Read_Master_Log_Pos|Exec_Master_Log_Pos|Seconds_Behind' /srv/lab/replicas/*.txt\n"
     "P=$(awk '/Position:/{print $2}' /srv/lab/primary.txt)\n"
     "for f in /srv/lab/replicas/*.txt; do\n"
     "  n=$(basename $f .txt)\n"
     "  awk -v n=$n -v P=$P '/Slave_IO_Running:/{io=$2} /Slave_SQL_Running:/{sq=$2} /Read_Master_Log_Pos:/{rd=$2} /Exec_Master_Log_Pos:/{ex=$2} END{r=\"ok\"; if(io!=\"Yes\"||sq!=\"Yes\") r=\"stopped\"; else if(P-rd>=1000000) r=\"io\"; else if(rd-ex>=1000000) r=\"sql\"; print n, r, rd-ex}' $f\n"
     "done > /tmp/classified.txt\n"
     "awk '{print $1, $2}' /tmp/classified.txt > /srv/lab/diag.txt\n"
     "awk '$2==\"sql\"{print $3}' /tmp/classified.txt > /srv/lab/behind.txt\n\n"
     "# 가져오는 쪽이 뒤처진 replica 는 가져온 것을 모두 적용하고 있어서 Seconds_Behind_Master 가 0 으로 나옵니다. 지연이 없다는 뜻이 아니라, 가져온 만큼은 따라잡았다는 뜻입니다.",
     T7_SETUP,
     [chk('분류 결과가 맞다 (replica 이름과 분류가 한 줄씩)',
          "[ -s /srv/lab/diag.txt ] || exit 1; e=/tmp/.exp768.$$; " + T7_EXP + " | awk '{print $1, $2}' | sort > $e; "
          "sed 's/[[:space:]:=,]\\{1,\\}/ /g; s/^ //; s/ $//' /srv/lab/diag.txt | grep -v '^$' | sort > $e.got; cmp -s $e $e.got; r=$?; rm -f $e $e.got; exit $r"),
      chk('적용하지 못한 바이트 수가 맞다',
          "e=/tmp/.exp768b.$$; " + T7_EXP + " | awk '$2==\"sql\"{print $3}' > $e; [ -s $e ] && [ \"$(tr -d ' \\t\\r\\n' < /srv/lab/behind.txt 2>/dev/null)\" = \"$(cat $e)\" ]; r=$?; rm -f $e; exit $r"),
      chk('상태 출력 파일은 그대로다', T7_UNTOUCHED)])

# ---------------------------------------------------------------- 8 객관식·빈칸·순서
b.choice('History list length 가 몇 시간째 늘기만 한다', '락 대기도 없고 에러도 없는데 서버가 점점 느려집니다. `SHOW ENGINE INNODB STATUS` 의 **History list length**(정리되지 못한 undo 기록의 수)가 몇 시간째 계속 늘기만 합니다. 가장 먼저 확인할 것은?',
         '정리가 되려면 무엇이 끝나 있어야 하는지 생각해 보세요.',
         ['`innodb_trx` 에서 가장 오래전에 시작된 트랜잭션이 있는지, 읽기만 하는 세션도 포함해서',
          '`innodb_buffer_pool_size` 를 늘려서 undo 기록이 메모리에 더 오래 머물 수 있는지',
          '가장 최근에 시작된 트랜잭션이 어떤 행 락을 쥐고 있는지와 락 대기 목록 전체',
          '바이너리 로그가 몇 개 쌓여 있고 보관 기간(`expire_logs_days`)은 얼마인지'], 0,
         '변경 전 값(undo 기록)은 **그 시점의 데이터를 읽는 트랜잭션이 하나라도 남아 있으면** 정리(purge)할 수 없습니다. 업데이트가 계속 들어오는데 아주 오래된 트랜잭션 하나가 열려 있으면, 그 뒤에 쌓이는 기록이 모두 정리되지 못하고 남아 History list length 가 계속 늘어납니다. 읽기만 하고 COMMIT 을 잊은 세션도 해당됩니다. 그래서 `information_schema.innodb_trx` 의 `trx_started` 가 가장 오래된 행을 먼저 봅니다. 이 서버에서도 열린 트랜잭션이 있는 동안에는 `INNODB_METRICS` 의 `trx_rseg_history_len` 이 늘었다가, 그 트랜잭션이 끝나자 0 으로 줄었습니다. 버퍼 풀 크기, 행 락, 바이너리 로그 보관은 정리 지연과 직접 관계가 없습니다.')
b.fill('정렬이 임시 파일로 넘어갈 때 늘어나는 값', '`ORDER BY` 가 정렬할 데이터가 sort buffer 에 다 들어가지 않으면 서버는 조각을 임시 파일에 나눠 쓰고 **병합해서** 정렬합니다. 병합을 한 횟수를 세어 주는 서버 상태 값을 확인하는 문장입니다. 빈칸에 알맞은 이름을 고르세요.',
       '정렬 관련 상태 값이 여러 개 있습니다. 행 수를 세는 것과 병합 횟수를 세는 것은 다릅니다.',
       "SHOW GLOBAL STATUS LIKE '{0}';", ['Sort_merge_passes', 'Sort_rows', 'Sort_range', 'Sort_scan', 'Select_scan'], [0],
       '`Sort_merge_passes` 는 정렬 알고리즘이 임시 파일을 병합한 횟수입니다. 이 서버에서 `sort_buffer_size` 를 32KB 로 줄이고 5만 행을 정렬하면 약 20~30 번 늘었고, 32MB 로 키우면 거의 늘지 않았습니다. 이 값이 계속 크게 늘면 정렬용 버퍼를 늘리거나 정렬을 인덱스가 대신하게 합니다. `Sort_rows` 는 정렬한 행의 수, `Sort_range` 는 범위 조회에서 한 정렬 횟수, `Sort_scan` 은 전체 훑기 결과를 정렬한 횟수, `Select_scan` 은 첫 표를 전체 훑은 조회 수입니다.')
b.order('설정을 바꾸려고 서버를 계획해서 재시작하는 순서', '설정 파일의 값을 바꾸려면 서버를 재시작해야 합니다. 앱 트래픽은 계속 들어오고 있고, 서버를 끌 때는 **진행 중인 쓰기가 없는 것을 확인한 뒤** 정상 종료해야 합니다. 설정 파일은 서버가 꺼져 있는 동안 고치고, 서버가 다시 뜨면 **로그를 먼저 확인한 뒤에** 새 값이 적용되었는지 봅니다. 올바른 순서로 놓으세요.',
        '앞 단계가 끝나야 의미가 있는 단계가 어느 것인지 차례로 살펴보세요.',
        ['서버가 꺼져 있는 동안 설정 파일의 값을 고친다', '`mariadb-admin shutdown` 으로 서버를 정상 종료한다', '`information_schema.innodb_trx` 에 열린 트랜잭션이 남지 않았는지 본다',
         '`SHOW VARIABLES` 로 바꾼 값이 적용되었는지 확인한다', '`SET GLOBAL read_only=1` 로 앱의 새 쓰기를 막는다', '서버를 시작하고 에러 로그에 오류가 없는지 본다'], [4, 2, 1, 0, 5, 3],
        '새 쓰기를 먼저 막아야(`read_only`) 그 뒤에 "열린 트랜잭션이 없다"는 확인이 의미가 있고, 그 확인이 끝난 뒤 정상 종료해야 크래시 복구 없이 깔끔하게 내려갑니다. 설정 파일은 서버가 꺼진 동안 고쳐서 시작 때 읽히게 하고, 시작한 직후에는 에러 로그에서 오타나 잘못된 값 때문에 시작이 실패했거나 경고가 났는지 먼저 봅니다. 마지막으로 `SHOW VARIABLES` 로 실제 적용된 값을 확인합니다. `SET GLOBAL read_only` 는 재시작하면 설정 파일의 값으로 돌아가므로 따로 되돌릴 일이 없습니다.')

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    4: '''# 지금 값과 기본값을 나란히 본다
mariadb -e "SELECT @@sort_buffer_size, @@join_buffer_size, @@read_buffer_size, @@read_rnd_buffer_size"
mariadbd --no-defaults --verbose --help 2>/dev/null | grep -E '^(sort|join|read|read-rnd)-buffer-size '

''' + EX + '''# 기본값과 다른 하나만 기본값으로 돌린다
mariadb -e 'SET GLOBAL sort_buffer_size=2097152'

# 문제의 식으로 다시 계산한다. 1GB 는 1073741824 바이트다
mariadb -e 'SELECT @@global.innodb_buffer_pool_size + @@global.max_connections * (@@global.sort_buffer_size + @@global.join_buffer_size + @@global.read_buffer_size + @@global.read_rnd_buffer_size) AS total'

# 접속마다 잡히는 버퍼는 접속 수만큼 곱해진다. 하나를 64MB 로 키우면 접속 300개에서 약 19GB 가 된다''',
    6: '''# 누가 무엇을 기다리는지 본다. web 의 INSERT 들이 'Waiting for backup lock' 이고, nightly_dump 는 아무 일도 안 하고(Sleep) 붙어 있다
mariadb -e 'SHOW FULL PROCESSLIST'

''' + EX + '''# 잠금을 쥔 nightly_dump 접속의 Id 를 끊는다
mariadb -e 'KILL 9'

# 기다리던 INSERT 가 사라졌는지 본다
mariadb -e 'SHOW FULL PROCESSLIST'

# 백업 도구가 FLUSH TABLES WITH READ LOCK 을 건 채 멈췄다. 이 잠금은 그 접속이 끝나야 풀린다(UNLOCK TABLES 는 같은 접속에서만 된다). 기다리던 INSERT 를 KILL 해서는 풀리지 않는다''',
    7: '''# primary 의 지금 위치
grep Position /srv/lab/primary.txt

# replica 마다 가져온 위치(Read), 적용한 위치(Exec), 두 스레드가 도는지 본다
grep -E '_Running:|Read_Master|Exec_Master' /srv/lab/replicas/*.txt

''' + EX + '''# 분류: 스레드에 No 가 있으면 stopped, Read 가 primary 보다 한참 작으면 io, Read 는 비슷한데 Exec 가 한참 작으면 sql, 나머지는 ok
cat > /srv/lab/diag.txt <<'EOF'
db-r1 stopped
db-r2 ok
db-r3 io
db-r4 sql
EOF

# 적용하지 못한 양은 sql 인 replica 의 Read - Exec
echo $((760561850 - 713999919)) > /srv/lab/behind.txt
cat /srv/lab/behind.txt

# io 인 replica 는 가져온 것을 모두 적용해서 Seconds_Behind_Master 가 0 이다. 지연이 없다는 뜻이 아니라, 가져온 만큼은 따라잡았다는 뜻이다''',
})

if __name__ == '__main__':
    preview(b)
