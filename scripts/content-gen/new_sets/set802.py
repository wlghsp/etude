import sys, os, base64; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 802: MariaDB 표·인덱스 실습 3 (단원 46 "SQL 4 · 테이블과 인덱스" 의 세 번째 실습 짝). 방향(사용자 결정): SQL 을 쓰는 연습이 아니라, "어제는 빨랐는데 오늘은 느리다" 를
# EXPLAIN 이 아니라 실제로 읽은 행 수(Handler_read_*·버퍼 풀 읽기 요청)와 쓰기 앱이 겪은 멈춤으로 재고, 서버 설정·통계·표 변경 방식에서 원인을 찾아 가장 작게 고치는 판단을 훈련한다.
# 비교한 세트(데이터베이스 분야 터미널·퀴즈 전체 + 단원 46 퀴즈 164·334·369·371·505·506·525·526·560 + 실습 짝 747·773 + 561·558·559·506 + 형제 세트 set794~801; 같은 도구를 DB 에서 질의):
#  - 505(EXPLAIN 읽기·함수/계산/문자열-숫자 비교·선두 컬럼·Using index·filesort), 506(슬로우 로그·dumpslow·ANALYZE 로 고치기 전 값 기록·조건 둘이면 복합 인덱스·OR·상관 서브쿼리·키셋 페이징·
#    통계가 낡았을 때 ANALYZE TABLE 로 n_rows 읽기), 559(Handler_read_rnd_next 로 전체 훑기 구분), 561(ADD COLUMN ALGORITHM 지정·INT→BIGINT 의 LOCK=NONE 거절 메시지·COPY·인덱스 추가), 558(MDL 대기),
#  - 747(자료형·FK·CHECK·겹치는/안 쓰는 인덱스·접두 인덱스·생성 열·JOIN 열 자료형), 773(JOIN 열 문자 집합·ORDER BY LIMIT 의 인덱스 오판·index_merge=off 설정·DISABLE KEYS/IGNORED·복합 인덱스 가운데 열 건너뜀,
#    객관식 '선택도가 낮아 인덱스를 안 쓰는 것이 옳다'·빈칸 Cardinality·순서 MyISAM 적재), 768(서버 상태 읽기 4), 800(복제·백업).
#  - alter_algorithm·old_alter_table·innodb_online_alter_log_max_size·ERROR 1799·eq_range_index_dive_limit·STATS_AUTO_RECALC·FORCE INDEX(터미널)·ALGORITHM=NOCOPY·OPTIMIZE TABLE 은
#    터미널·퀴즈 어디에도 없다(질의로 확인). FORCE INDEX 는 773 의 객관식이 판단만 묻고, 이 세트의 3번은 실제 SQL 파일의 힌트를 측정해 고친다.
# 이 세트의 새 각도 (모두 "서버의 실제 숫자" 로 채점하고, 쓰기 앱이 계속 도는 서버에서 멈춤을 잰다):
#  1 ADD COLUMN 하나에 쓰기가 몇 초씩 멈춘다: 서버 변수(오래된 가이드의 old_alter_table)가 모든 ALTER 를 복사 방식으로 만든다 (561 은 ALGORITHM 절을 직접 쓰는 과제, 기본 동작을 정하는 변수는 없다)
#  2 인덱스를 ALGORITHM=INPLACE, LOCK=NONE 으로 만들다 ERROR 1799: 쓰기가 많아 온라인 변경 기록이 한도를 넘는다 (561:4 는 한도가 넉넉해 성공하는 경우)
#  3 FORCE INDEX 가 박힌 보고서 SQL: 값의 96% 를 고르는 쿼리가 오히려 느리다. 고쳐도 드문 값 쿼리는 인덱스를 그대로 타야 한다 (둘 다 측정, 773 객관식과 달리 직접 고친다)
#  4 IN 목록이 200개를 넘자마자 표 전체 읽기로 바뀐다: eq_range_index_dive_limit (EXPLAIN 도 같은 쿼리가 목록 길이만 달라 계획이 바뀌는 것을 보여 준다)
#  5 통계가 얼어 있는 표(STATS_AUTO_RECALC=0): 이관으로 값 분포가 바뀐 뒤 JOIN 이 엉뚱한 인덱스를 고른다 (506:9 는 n_rows 숫자를 읽어 저장하는 과제이고, 이쪽은 인덱스 Cardinality 가 계획을 뒤집는다)
#  6 릴리스 ALTER 일곱 개 중 쓰기를 막는 것 가려내기: 서버가 INSTANT·INPLACE+LOCK=NONE 을 거절하는지로 채점기가 직접 판정한다 (561 은 한 문장씩)
# 객관식(큰 InnoDB 표의 OPTIMIZE TABLE 이 쓰기를 막나), 빈칸(표를 다시 만드는 변경만 거절하는 ALGORITHM 값), 순서(쓰기가 계속되는 표에 인덱스 추가를 확인하며 진행하는 순서)
# 채점: 학습자 SQL 은 채점기가 정한 읽기 전용 계정(OS 사용자 nobody, unix_socket)으로 timeout 을 씌워 돌리고, 기대값은 채점 스크립트 안의 질의로 그때그때 만든다(학습자가 읽거나 쓸 수 있는
#  파일에 두지 않는다). 쓰기 앱의 멈춤은 앱이 실제로 남긴 행의 시각 간격으로 잰다. 점검마다 바꾼 열·인덱스·행은 끝에 되돌린다. 서버는 127.0.0.1 과 유닉스 소켓만 연다(이미지 기본값).

def put(path, text):
    return f"echo {base64.b64encode(text.encode()).decode()} | base64 -d > {path}"

LABCNF = '/etc/mysql/mariadb.conf.d/70-lab.cnf'
DOWN = ("pkill -f '^mariadb -e CALL' >/dev/null 2>&1; mariadb-admin shutdown >/dev/null 2>&1; "
        "for i in $(seq 1 60); do mariadb-admin ping >/dev/null 2>&1 || break; sleep 0.5; done; pkill mariadbd >/dev/null 2>&1; pkill mysqld_safe >/dev/null 2>&1; sleep 0.5; "
        "[ -d /var/tmp/.mycnf802 ] || cp -a /etc/mysql /var/tmp/.mycnf802; rm -rf /etc/mysql; cp -a /var/tmp/.mycnf802 /etc/mysql; "
        "rm -rf /opt/lab /srv/lab /tmp/.g_* /tmp/.g.sh; mkdir -p /opt/lab /srv/lab; chmod 755 /opt/lab /srv/lab")
def cfg(text): return put(LABCNF, "[mysqld]\n" + text)
def sqlrun(sql):
    """긴 SQL 을 파일로 풀어 한 번에 실행하고 지운다 (셸 따옴표가 겹치지 않게)"""
    return put('/srv/.lab_setup.sql', sql) + "; mariadb --default-character-set=utf8mb4 < /srv/.lab_setup.sql; rm -f /srv/.lab_setup.sql"
def grader(code, args=''):
    """긴 채점 스크립트는 파일로 풀어 실행하고 지운다 (셸 따옴표가 겹치지 않게)"""
    return put('/tmp/.g.sh', code) + f"; sh /tmp/.g.sh {args}; r=$?; rm -f /tmp/.g.sh /tmp/.g_*; [ $r = 0 ]"
# 시드 뒤 더러운 페이지(체크포인트 밀린 일)를 비워 두어, 쓰기 앱의 멈춤 측정에 시드의 쓰기 폭풍이 섞이지 않게 한다
FLUSHWAIT = ("mariadb -e 'SET GLOBAL innodb_max_dirty_pages_pct=0; SET GLOBAL innodb_max_dirty_pages_pct_lwm=0.001; SET GLOBAL innodb_io_capacity=4000; SET GLOBAL innodb_io_capacity_max=8000'; "
             "for i in $(seq 1 80); do d=$(mariadb -N -e \"SHOW GLOBAL STATUS LIKE 'Innodb_buffer_pool_pages_dirty'\" | cut -f2); [ \"${d:-9999}\" -lt 300 ] && break; sleep 0.5; done; "
             "mariadb -e 'SET GLOBAL innodb_max_dirty_pages_pct=90; SET GLOBAL innodb_max_dirty_pages_pct_lwm=0; SET GLOBAL innodb_io_capacity=200; SET GLOBAL innodb_io_capacity_max=2000'")
def WRITER(proc): return f"(setsid mariadb -e 'CALL {proc}()' </dev/null >/dev/null 2>&1 &); sleep 1.5"
# 쓰기 앱: 일정한 간격으로 행을 넣는 저장 프로시저. SYSDATE 는 실행 시각이라 멈춤이 행 사이의 시각 간격으로 남는다
def WPROC(db, tbl, cols, vals):
    return (f"\nDELIMITER //\nCREATE PROCEDURE {db}.{tbl}_writer() BEGIN\n DECLARE CONTINUE HANDLER FOR SQLEXCEPTION DO SLEEP(0.05);\n LOOP\n"
            f"  INSERT INTO {db}.{tbl} ({cols}) VALUES ({vals});\n  DO SLEEP(0.004);\n END LOOP;\nEND//\nDELIMITER ;\n")
# 쓰기 앱 멈춤: src='w' 행의 시각 간격 가운데 가장 긴 것(마이크로초). 행이 없으면 아주 큰 값
def GAP(tbl, since=''):
    w = f" AND ts >= '{since}' - INTERVAL 1 SECOND" if since else ''
    return (f"SELECT IFNULL(MAX(g),99999999) FROM (SELECT TIMESTAMPDIFF(MICROSECOND, LAG(ts) OVER (ORDER BY id), ts) AS g FROM {tbl} WHERE src='w'{w}) x")

b = SetBuilder(802, 'MariaDB 표·인덱스 실습 3: 어제는 빨랐는데 오늘은 느리다 — 쓰기를 멈추는 ALTER, 인덱스를 못 만드는 ERROR 1799, 힌트가 박힌 보고서, IN 목록의 갈림길, 얼어 있는 통계, 릴리스 ALTER 가려내기',
               '같은 쿼리가 어제는 빨랐는데 오늘은 느릴 때, EXPLAIN 한 줄이 아니라 실제로 읽은 행 수와 쓰기 앱이 겪은 멈춤을 재서 원인을 찾습니다. 모든 ALTER 를 복사 방식으로 만드는 서버 변수, 쓰기가 많은 표의 온라인 인덱스 추가가 내는 ERROR 1799, 값의 대부분을 고르는데 FORCE INDEX 가 박힌 보고서, IN 목록이 길어지면 갈라지는 실행 계획, 이관 뒤에도 얼어 있는 통계, 릴리스 ALTER 일곱 개 중 쓰기를 막는 것을 서버가 직접 판정한 결과로 가려냅니다.',
               'linux-db', '데이터베이스', 46, 90, '⏱️',
               [{"title": "ALTER TABLE (ALGORITHM·LOCK)", "url": "https://mariadb.com/kb/en/alter-table/"}, {"title": "InnoDB 온라인 DDL 개요", "url": "https://mariadb.com/kb/en/innodb-online-ddl-overview/"},
                {"title": "ANALYZE FORMAT=JSON", "url": "https://mariadb.com/kb/en/analyze-format-json/"}, {"title": "InnoDB 영구 통계", "url": "https://mariadb.com/kb/en/innodb-persistent-statistics/"},
                {"title": "서버 시스템 변수", "url": "https://mariadb.com/kb/en/server-system-variables/"}], 802)

# ---------------------------------------------------------------- 1 ADD COLUMN 하나에 쓰기가 몇 초씩 멈춘다
ORD_SQL = ("DROP DATABASE IF EXISTS shop; CREATE DATABASE shop; USE shop; "
           "CREATE TABLE orders (id BIGINT AUTO_INCREMENT PRIMARY KEY, ts DATETIME(6) NOT NULL, src CHAR(1) NOT NULL, customer_id INT NOT NULL, amount INT NOT NULL, note VARCHAR(150) NOT NULL) ENGINE=InnoDB; "
           "INSERT INTO orders (ts, src, customer_id, amount, note) SELECT SYSDATE(6) - INTERVAL seq SECOND, 's', 1 + seq % 5000, 1 + seq % 900, REPEAT('x', 120) FROM seq_1_to_500000; "
           + WPROC('shop', 'orders', 'ts, src, customer_id, amount, note', "SYSDATE(6), 'w', 1 + FLOOR(RAND()*5000), 1 + FLOOR(RAND()*900), 'order'").replace('orders_writer', 'order_writer'))
T1_CFG = "# 2016 년 MySQL 5.5 에서 옮겨 올 때 받은 이관 가이드에서 가져온 설정\nold_alter_table=1\n# 동시 접속 한도\nmax_connections=150\n"
T1_REL = "-- 이번 주 배포: 쿠폰 번호 열 추가\nALTER TABLE shop.orders ADD COLUMN coupon_id INT NULL;\n"
T1_SETUP = (DOWN + "; " + cfg(T1_CFG) + "; " + DBUP + "; " + sqlrun(ORD_SQL) + "; " + FLUSHWAIT + "; " + put('/opt/lab/release.sql', T1_REL) + "; " + WRITER('shop.order_writer'))
T1_G = r"""M="mariadb -N"
alive() { n=$($M -e "SELECT COUNT(*) FROM shop.orders WHERE src='w' AND ts > SYSDATE(6) - INTERVAL 3 SECOND" 2>/dev/null); [ "${n:-0}" -ge 3 ]; }
gap() { $M -e "$GAPSQL" 2>/dev/null; }
alive || exit 1
[ "$($M -e "SELECT CONCAT(@@global.alter_algorithm, '/', @@global.old_alter_table)" 2>/dev/null)" = "DEFAULT/DEFAULT" ] || exit 1
[ "$($M -e "SELECT COUNT(*) FROM shop.orders WHERE src='s'" 2>/dev/null)" = 500000 ] || exit 1
t=$(date +%s%N)
case $1 in
1) UP="ADD COLUMN chk_$t INT NULL"; DN="DROP COLUMN chk_$t";;
2) UP="ADD KEY chk_$t (customer_id)"; DN="DROP KEY chk_$t";;
esac
t0=$($M -e "SELECT SYSDATE(6)")
GAPSQL="SELECT IFNULL(MAX(g),99999999) FROM (SELECT TIMESTAMPDIFF(MICROSECOND, LAG(ts) OVER (ORDER BY id), ts) AS g FROM shop.orders WHERE src='w' AND ts >= '$t0' - INTERVAL 1 SECOND) x"
timeout 12 mariadb shop -e "ALTER TABLE orders $UP" >/dev/null 2>&1; r1=$?
timeout 12 mariadb shop -e "ALTER TABLE orders $DN" >/dev/null 2>&1
sleep 0.5
g=$(gap)
mariadb shop -e "ALTER TABLE orders DROP KEY IF EXISTS chk_$t, DROP COLUMN IF EXISTS chk_$t" >/dev/null 2>&1
[ "$r1" = 0 ] && [ "${g:-99999999}" -lt 500000 ] && alive
"""
T1_P = r"""e() { mariadbd --user=mysql --help --verbose 2>/dev/null | awk -v k="$1" '$1==k{print $2}'; }
a=$(e alter-algorithm); o=$(e old-alter-table)
[ "$a/$o" = "DEFAULT/DEFAULT" ] || exit 1
[ "$(e max-connections)" = 150 ]
"""
b.nt('ADD COLUMN 하나에 주문 저장이 몇 초씩 멈춘다: 지난달에는 순식간이었다',
     '주문 앱은 `shop.orders` 에 주문을 계속 저장하고 있습니다(저장 프로시저 `shop.order_writer()` 를 도는 세션 하나이고, `SHOW PROCESSLIST` 에서 `Time` 이 계속 늘어나는 세션입니다). 이번 배포의 `ALTER TABLE`(`/opt/lab/release.sql`, 열 하나 추가)을 운영에서 돌리자 주문 저장이 몇 초 멈췄습니다. 지난달 같은 종류의 열 추가는 순식간에 끝났다고 합니다.\n\n'
     '서버 쪽 원인을 찾아 고치세요. 앞으로 `ALGORITHM` 이나 `LOCK` 을 **따로 적지 않고** 평소처럼 `ALTER TABLE` 을 해도 열 추가와 인덱스 추가가 주문 저장을 멈추게 하지 않아야 하고, 서버를 **다시 시작한 뒤에도** 같아야 합니다. '
     '서비스 중이므로 서버는 다시 시작하지 마세요. 설정 파일에 있는 다른 설정은 그대로 둡니다. ALTER 의 기본 동작은 서버가 알아서 고르는 기본 상태여야 하고, 기존 주문 행은 그대로 있어야 합니다.\n\n'
     '(채점은 이름이 겹치지 않는 열과 인덱스를 잠깐 추가했다가 지우며 주문 앱의 저장이 얼마나 멈췄는지 잽니다. 쓰기 앱은 그대로 돌아야 합니다.)',
     'ALTER 의 기본 동작을 정하는 서버 변수가 있습니다. 변수 목록에서 ALTER 와 관련된 것을 찾고, 지금 값과 설정 파일 양쪽을 함께 확인하세요.',
     "mariadb -e \"SHOW GLOBAL VARIABLES LIKE '%alter%'\"                       # old_alter_table 이 COPY 로 되어 있다\n"
     "grep -rn old_alter_table /etc/mysql/                                      # 이관 가이드에서 가져온 설정 줄\n"
     "sed -i '/^old_alter_table/d' /etc/mysql/mariadb.conf.d/70-lab.cnf\n"
     "mariadb -e \"SET GLOBAL old_alter_table=DEFAULT\"\n"
     "mariadb -e \"SHOW GLOBAL VARIABLES LIKE '%alter%'\"\n\n"
     "# old_alter_table 이 켜져 있으면 서버는 ALGORITHM 을 적지 않은 모든 ALTER 를 표 전체를 복사하는 방식(COPY)으로 처리한다. 복사하는 동안 그 표의 쓰기가 막혀서, 열 추가도 몇 초씩 저장이 멈춘다. "
     "끄면 서버가 가장 가벼운 방식을 스스로 고르므로 열 추가는 INSTANT(메타데이터만 바꿈), 인덱스 추가는 INPLACE 와 LOCK=NONE(쓰기를 받으며 만듦)으로 끝난다. "
     "SET GLOBAL 만 하면 지금 서버에만 적용되고 다음 재시작에 되돌아가므로 설정 파일의 줄도 지워야 한다. alter_algorithm 변수는 같은 동작을 정하는 새 이름이다(old_alter_table 을 켜면 둘 다 COPY 로 보인다)",
     T1_SETUP,
     [chk('ALGORITHM 을 적지 않은 열 추가 중에도 주문 저장이 멈추지 않는다', grader(T1_G, '1')),
      chk('ALGORITHM 을 적지 않은 인덱스 추가 중에도 주문 저장이 멈추지 않는다', grader(T1_G, '2')),
      chk('서버를 다시 시작해도 같은 동작이고 다른 설정은 그대로다', grader(T1_P))])

# ---------------------------------------------------------------- 2 온라인 인덱스 추가가 ERROR 1799
LOG_SQL = ("DROP DATABASE IF EXISTS audit; CREATE DATABASE audit; USE audit; "
           "CREATE TABLE logs (id BIGINT AUTO_INCREMENT PRIMARY KEY, ts DATETIME(6) NOT NULL, src CHAR(1) NOT NULL, level TINYINT NOT NULL, message VARCHAR(300) NOT NULL) ENGINE=InnoDB; CREATE TABLE retention (id INT PRIMARY KEY, days INT NOT NULL) ENGINE=InnoDB; INSERT INTO retention VALUES (1, 90); "
           "INSERT INTO logs (ts, src, level, message) SELECT SYSDATE(6) - INTERVAL seq SECOND, 's', seq % 5, CONCAT(MD5(seq), MD5(seq+1), MD5(seq+2), MD5(seq+3), MD5(seq+4), MD5(seq+5), MD5(seq+6), MD5(seq+7)) FROM seq_1_to_400000; "
           + WPROC('audit', 'logs', 'ts, src, level, message', "SYSDATE(6), 'w', 1, CONCAT(MD5(RAND()), MD5(RAND()), MD5(RAND()), MD5(RAND()), MD5(RAND()), MD5(RAND()), MD5(RAND()), MD5(RAND()))").replace('logs_writer', 'log_writer'))
T2_CFG = "# 메모리를 아끼려고 줄여 둔 값\ninnodb_online_alter_log_max_size=65536\ninnodb_sort_buffer_size=65536\n# 동시 접속 한도\nmax_connections=150\n"
T2_SETUP = DOWN + "; " + cfg(T2_CFG) + "; " + DBUP + "; " + sqlrun(LOG_SQL) + "; " + FLUSHWAIT + "; " + WRITER('audit.log_writer')
T2_G = r"""M="mariadb -N"
alive() { n=$($M -e "SELECT COUNT(*) FROM audit.logs WHERE src='w' AND ts > SYSDATE(6) - INTERVAL 3 SECOND" 2>/dev/null); [ "${n:-0}" -ge 3 ]; }
case $1 in
1) r=$($M -e "SELECT CONCAT(GROUP_CONCAT(column_name ORDER BY seq_in_index), ':', MAX(IFNULL(sub_part,0)), ':', COUNT(*)) FROM information_schema.statistics WHERE table_schema='audit' AND table_name='logs' AND index_name='k_msg'" 2>/dev/null)
   [ "$r" = "message:0:1" ];;
2) alive || exit 1
   g=$($M -e "SELECT IFNULL(MAX(g),99999999) FROM (SELECT TIMESTAMPDIFF(MICROSECOND, LAG(ts) OVER (ORDER BY id), ts) AS g FROM audit.logs WHERE src='w') x" 2>/dev/null)
   [ "${g:-99999999}" -lt 800000 ] || exit 1
   # 표를 복사해 다시 만들면 표 번호가 새로 매겨진다: 설정할 때 바로 뒤에 만든 retention 보다 번호가 작아야 처음 그 표 그대로다
   [ "$($M -e "SELECT (SELECT table_id FROM information_schema.innodb_sys_tables WHERE name='audit/logs') < (SELECT table_id FROM information_schema.innodb_sys_tables WHERE name='audit/retention')" 2>/dev/null)" = 1 ] || exit 1
   [ "$($M -e "SELECT COUNT(*) FROM audit.logs WHERE src='s'" 2>/dev/null)" = 400000 ];;
3) v=$($M -e "SELECT @@global.innodb_online_alter_log_max_size" 2>/dev/null); [ "${v:-0}" -ge 16777216 ];;
4) e() { mariadbd --user=mysql --help --verbose 2>/dev/null | awk -v k="$1" '$1==k{print $2}'; }
   v=$(e innodb-online-alter-log-max-size); [ "${v:-0}" -ge 16777216 ] && [ "$(e max-connections)" = 150 ];;
esac
"""
b.nt('로그 표에 인덱스를 온라인으로 만들다가 ERROR 1799 로 끝난다',
     '`audit.logs` 에는 서비스가 로그를 계속 쌓고 있습니다(저장 프로시저 `audit.log_writer()` 를 도는 세션 하나입니다). 검색 화면 때문에 `message` 열 **전체**로 찾는 인덱스 `k_msg` 가 필요합니다. 서비스를 멈추지 않으려고 `ALGORITHM=INPLACE, LOCK=NONE` 을 지정해 만들었는데 도중에 오류가 나며 끝납니다.\n\n'
     '`k_msg` 를 만드세요. 조건은 이렇습니다.\n- 로그를 쌓는 서비스는 멈추지 않아야 합니다. 서버를 다시 시작하거나 쓰기를 막는 방식(표를 복사하는 방식)으로 만들면 안 됩니다.\n'
     '- 다음 인덱스 추가 때도 같은 일이 생기지 않게 서버 설정을 고쳐 두고, 서버를 다시 시작해도 유지돼야 합니다. 설정 파일의 다른 설정은 그대로 둡니다.\n- 로그를 쌓는 서비스가 한 번이라도 멈췄다면(예: 복사 방식으로 만들었다면) 과제를 초기화해서 다시 시작하세요. 기존 로그 행도 지우면 안 됩니다.',
     '오류 메시지는 어디를 고치라는지 알려 줍니다. 온라인으로 인덱스를 만드는 동안 들어온 변경을 어딘가에 쌓아 두었다가 마지막에 반영한다는 점을 생각해 보세요. 그 한도의 기본값이 얼마인지 문서에서 찾아 보고, 지금 서버에 바로 적용되는 값인지 설정 파일도 고쳐야 하는지 함께 확인하세요.',
     "mariadb audit -e \"ALTER TABLE logs ADD KEY k_msg (message), ALGORITHM=INPLACE, LOCK=NONE\"      # ERROR 1799 ... innodb_online_alter_log_max_size\n"
     "mariadb -e \"SHOW GLOBAL VARIABLES LIKE 'innodb_online_alter_log_max_size'\"                    # 65536\n"
     "mariadb -e \"SET GLOBAL innodb_online_alter_log_max_size=134217728\"\n"
     "sed -i '/^innodb_online_alter_log_max_size/d' /etc/mysql/mariadb.conf.d/70-lab.cnf\n"
     "mariadb audit -e \"ALTER TABLE logs ADD KEY k_msg (message), ALGORITHM=INPLACE, LOCK=NONE\"\n\n"
     "# 온라인 인덱스 추가는 만드는 동안 들어온 INSERT·UPDATE 를 변경 기록에 쌓아 두었다가 마지막에 반영한다. 기록이 innodb_online_alter_log_max_size 를 넘으면 ALTER 는 ERROR 1799 로 되돌려지고(표는 그대로, 서비스도 멈추지 않는다), "
     "한도를 올린 뒤 다시 하면 된다. 이 서버는 설정 파일에서 변경 기록을 쌓는 단위(innodb_sort_buffer_size)도 64KB 로 줄여 두어 한도에 쉽게 닿는다(기본 1MB 에서는 같은 쓰기량으로 오류가 나지 않았다). 이 변수는 서버를 켠 채로 바꿀 수 있어 서비스를 다시 시작할 필요가 없다. 기본값은 128MB 이고 설정 파일의 줄은 재시작 때 되돌아오지 않게 지우거나 올려 둔다. "
     "ALGORITHM=COPY 로 만들면 오류는 없지만 복사하는 동안 로그 저장이 멈춘다(표 전체를 다시 쓰므로)",
     T2_SETUP,
     [chk('message 전체로 찾는 인덱스 k_msg 가 있다', grader(T2_G, '1')),
      chk('로그를 쌓는 서비스가 계속 돌고 있고 한 번도 크게 멈추지 않았다', grader(T2_G, '2')),
      chk('지금 서버의 온라인 변경 기록 한도가 넉넉하다', grader(T2_G, '3')),
      chk('서버를 다시 시작해도 한도가 넉넉하고 다른 설정은 그대로다', grader(T2_G, '4'))])

# ---------------------------------------------------------------- 3 FORCE INDEX 가 박힌 보고서
DESK_SQL = ("DROP DATABASE IF EXISTS desk; CREATE DATABASE desk; USE desk; "
            "CREATE TABLE tickets (id INT AUTO_INCREMENT PRIMARY KEY, status VARCHAR(10) NOT NULL, created DATE NOT NULL, amount INT NOT NULL, note VARCHAR(100) NOT NULL, KEY k_status (status)) ENGINE=InnoDB; "
            "INSERT INTO tickets (status, created, amount, note) SELECT IF(seq % 25 = 0, 'open', 'closed'), DATE('2026-01-01') + INTERVAL seq % 300 DAY, 1 + seq % 997, REPEAT('n', 90) FROM seq_1_to_200000; ANALYZE TABLE tickets; "
            "DROP USER IF EXISTS 'nobody'@'localhost'; CREATE USER 'nobody'@'localhost' IDENTIFIED VIA unix_socket; GRANT SELECT ON desk.* TO 'nobody'@'localhost'; "
            "GRANT USAGE ON *.* TO 'nobody'@'localhost' IDENTIFIED VIA unix_socket WITH MAX_STATEMENT_TIME 10;")
T3_CLOSED = "-- 종료된 티켓의 날짜별 건수와 금액 (매일 아침 보고서)\nSELECT created, COUNT(*) AS n, SUM(amount) AS total\nFROM tickets FORCE INDEX (k_status)\nWHERE status = 'closed'\nGROUP BY created\nORDER BY created;\n"
T3_OPEN = "-- 아직 열려 있는 티켓 중 오래된 것 50건 (상담원 화면)\nSELECT id, created, amount\nFROM tickets FORCE INDEX (k_status)\nWHERE status = 'open'\nORDER BY created, id\nLIMIT 50;\n"
T3_RUN = "#!/bin/sh\n# 보고서 두 개를 읽기 전용 계정(nobody)으로 돌리는 스크립트\nfor f in /opt/lab/closed_report.sql /opt/lab/open_queue.sql; do\n  echo \"== $f\"\n  su -s /bin/sh nobody -c 'mariadb -N desk' < $f | tail -3\ndone\n"
T3_SETUP = (DOWN + "; " + DBUP + "; " + sqlrun(DESK_SQL) + "; " + put('/opt/lab/closed_report.sql', T3_CLOSED) + "; " + put('/opt/lab/open_queue.sql', T3_OPEN) + "; " + put('/opt/lab/run_reports.sh', T3_RUN)
            + "; chmod 644 /opt/lab/*.sql; chmod 755 /opt/lab/run_reports.sh")
T3_G = r"""f=$1
t=$(date +%s%N)
M="mariadb -N"
cleanup() { $M -e "DELETE FROM desk.tickets WHERE note='chk$t'" >/dev/null 2>&1; }
case $f in
closed) FILE=/opt/lab/closed_report.sql
  REF="SELECT created, COUNT(*) AS n, SUM(amount) AS total FROM tickets IGNORE INDEX (k_status) WHERE status = 'closed' GROUP BY created ORDER BY created";;
open) FILE=/opt/lab/open_queue.sql
  REF="SELECT id, created, amount FROM tickets IGNORE INDEX (k_status) WHERE status = 'open' ORDER BY created, id LIMIT 50";;
esac
[ -s $FILE ] || exit 1
# 힌트 FORCE INDEX 가 (주석을 뺀) 파일에 남아 있으면 안 된다
sed -e 's/--.*$//' -e 's/#.*$//' $FILE | tr '\n' ' ' | sed 's#/\*[^*]*\*/##g' | grep -qi 'force[[:space:]]*\(index\|key\)' && exit 1
# 표와 인덱스와 행은 그대로다
[ "$($M -e "SELECT CONCAT(COUNT(*), ':', SUM(index_name='PRIMARY' AND column_name='id'), ':', SUM(index_name='k_status' AND column_name='status')) FROM information_schema.statistics WHERE table_schema='desk' AND table_name='tickets'" 2>/dev/null)" = "2:1:1" ] || exit 1
[ "$($M -e "SELECT COUNT(*) FROM desk.tickets WHERE note NOT LIKE 'chk%'" 2>/dev/null)" = 200000 ] || exit 1
# 학습자 파일에서 클라이언트 명령(백슬래시 명령, system, source)을 막는다
grep -q -E '\\|^[[:space:]]*(system|source)[[:space:]]' $FILE && exit 1
$M -e "INSERT INTO desk.tickets (status, created, amount, note) VALUES ('closed','2027-01-02',$((t % 900 + 100)),'chk$t'),('open','2020-01-01',$((t % 700 + 100)),'chk$t')" || exit 1
$M desk -e "$REF" > /tmp/.g_exp 2>/dev/null
[ -s /tmp/.g_exp ] || { cleanup; exit 1; }
b0=$($M -e "SHOW GLOBAL STATUS LIKE 'Innodb_buffer_pool_read_requests'" | cut -f2)
( echo "SELECT 'S$t';"; echo "SHOW SESSION STATUS LIKE 'Handler_read%';"; echo "SELECT 'R$t';"; cat $FILE; echo; echo ";"; echo "SELECT 'E$t';"; echo "SHOW SESSION STATUS LIKE 'Handler_read%';" ) > /tmp/.g_in.sql
su -s /bin/sh nobody -c "timeout 12 mariadb -N --force desk" < /tmp/.g_in.sql > /tmp/.g_out 2>/dev/null
b1=$($M -e "SHOW GLOBAL STATUS LIKE 'Innodb_buffer_pool_read_requests'" | cut -f2)
cleanup
awk -v r="R$t" -v e="E$t" '$0==r{p=1;next} $0==e{p=0} p' /tmp/.g_out > /tmp/.g_got
cmp -s /tmp/.g_got /tmp/.g_exp || exit 1
rnd=$(awk -v e="E$t" '$0==e{p=1;next} p&&$1=="Handler_read_rnd_next"{print $2}' /tmp/.g_out | tail -1)
[ -n "$rnd" ] || exit 1
bpr=$((b1 - b0))
case $f in
closed) nxt=$(awk -v e="E$t" '$0==e{p=1;next} p&&$1=="Handler_read_next"{print $2}' /tmp/.g_out | tail -1); [ -n "$nxt" ] && [ "$nxt" -lt 20000 ];;
open) [ "$rnd" -lt 2000 ];;
esac
"""
b.nt('아침 보고서가 느려졌다: 인덱스를 강제로 쓰게 했는데 오히려 더 읽는다',
     '`desk.tickets`(20만 건)의 보고서 쿼리 두 개가 SQL 파일로 있습니다. 누군가 "인덱스를 확실히 타게" 하려고 두 쿼리에 힌트를 박아 두었는데, 아침 보고서(`/opt/lab/closed_report.sql`)가 점점 느려져서 두 파일을 다시 보게 되었습니다. 두 쿼리를 읽기 전용 계정으로 돌리는 방법은 `/opt/lab/run_reports.sh` 에 있습니다.\n\n'
     '- `/opt/lab/closed_report.sql` : 종료된 티켓의 날짜별 건수와 금액\n- `/opt/lab/open_queue.sql` : 열려 있는 티켓 중 오래된 50건 (상담원 화면)\n\n'
     '두 파일을 고쳐서 **결과는 지금과 똑같이** 나오면서 각각 필요한 만큼만 읽게 하세요. 표와 인덱스는 건드리지 않습니다. 채점은 읽기 전용 계정으로 두 쿼리를 실제로 돌려 서버가 읽은 행·페이지 수를 재고, 임시 행을 하나씩 더해서 결과가 그때 데이터를 그대로 따라가는지도 봅니다.',
     '`ANALYZE FORMAT=JSON` 이나 `SHOW SESSION STATUS LIKE \'Handler_read%\'` 로 두 쿼리가 실제로 얼마나 읽는지 재 보세요. 조건에 맞는 행이 전체의 몇 퍼센트인지, 인덱스로 찾은 뒤에 행을 다시 찾아가는 일이 몇 번 생기는지도 같이 생각해 보세요.',
     "cat /opt/lab/run_reports.sh\nmariadb desk -e \"SELECT status, COUNT(*) FROM tickets GROUP BY status\"      # closed 96%, open 4%\n"
     "mariadb desk -e \"EXPLAIN SELECT COUNT(*) FROM tickets WHERE status='closed'\"                # 힌트가 없으면 type ALL\n"
     "sed -i 's/ FORCE INDEX (k_status)//' /opt/lab/closed_report.sql /opt/lab/open_queue.sql\nsh /opt/lab/run_reports.sh\n\n"
     "# status='closed' 는 전체의 96% 라서 FORCE INDEX 를 박으면 인덱스 항목 19만 개를 읽고 행마다 다시 찾아가므로 버퍼 풀 읽기 요청이 힌트 없을 때의 수백 배로 늘어난다(실제 측정: 힌트 있음 약 57만 번에 0.16초, 없음 약 1.7천 번에 0.05초). "
     "힌트를 빼면 서버가 값마다 알맞게 고른다: closed 는 표 전체 읽기, open(4%)은 인덱스. 그래서 open_queue.sql 은 힌트가 있어도 없어도 같지만, 두 파일 모두 힌트를 빼는 것이 맞다. "
     "closed 쪽에만 IGNORE INDEX 를 쓰는 것도 같은 결과이고, 두 쿼리 모두 IGNORE INDEX 로 바꾸면 open 이 표 전체를 읽어 오히려 느려진다",
     T3_SETUP,
     [chk('종료 티켓 보고서의 결과가 맞고 필요한 만큼만 읽는다', grader(T3_G, 'closed')),
      chk('열린 티켓 화면의 결과가 맞고 인덱스로 적게 읽는다', grader(T3_G, 'open'))])

# ---------------------------------------------------------------- 4 IN 목록이 길어지면 표 전체 읽기
CRM_SQL = ("DROP DATABASE IF EXISTS crm; CREATE DATABASE crm; USE crm; "
           "CREATE TABLE activity (id INT AUTO_INCREMENT PRIMARY KEY, tenant_id INT NOT NULL, amount INT NOT NULL, note CHAR(40) NOT NULL, KEY k_tenant (tenant_id)) ENGINE=InnoDB STATS_PERSISTENT=1 STATS_SAMPLE_PAGES=2000; "
           "INSERT INTO activity (tenant_id, amount, note) SELECT IF(seq <= 380000, 1 + seq % 5, 6 + seq % 395), seq % 100, REPEAT('x', 40) FROM seq_1_to_400000; ANALYZE TABLE activity; "
           "CREATE TABLE team_tenants (team VARCHAR(10) NOT NULL, tenant_id INT NOT NULL, PRIMARY KEY (team, tenant_id)) ENGINE=InnoDB; "
           "INSERT INTO team_tenants SELECT 'alpha', seq FROM seq_100_to_249; INSERT INTO team_tenants SELECT 'beta', seq FROM seq_100_to_349; INSERT INTO team_tenants SELECT 'gamma', seq FROM seq_6_to_385; "
           "DROP USER IF EXISTS 'nobody'@'localhost'; CREATE USER 'nobody'@'localhost' IDENTIFIED VIA unix_socket; GRANT SELECT ON crm.* TO 'nobody'@'localhost'; "
           "GRANT USAGE ON *.* TO 'nobody'@'localhost' IDENTIFIED VIA unix_socket WITH MAX_STATEMENT_TIME 20;")
T4_DASH = ("#!/bin/sh\n# 사용: team_dashboard.sh 팀이름 — 팀의 고객사 번호를 모아 활동 건수와 금액을 읽기 전용 계정으로 조회한다 (앱이 보내는 쿼리와 같은 모양)\n"
           "team=$1\nids=$(mariadb -N crm -e \"SELECT GROUP_CONCAT(tenant_id) FROM team_tenants WHERE team='$team'\")\n"
           "su -s /bin/sh nobody -c \"mariadb -N crm -e \\\"SELECT COUNT(*), SUM(amount) FROM activity WHERE tenant_id IN ($ids)\\\"\"\n")
T4_SETUP = DOWN + "; " + DBUP + "; " + sqlrun(CRM_SQL) + "; " + put('/opt/lab/team_dashboard.sh', T4_DASH) + "; chmod 755 /opt/lab/team_dashboard.sh"
T4_G = r"""case $1 in
q) # 팀 고객사 목록 길이별로 앱과 같은 쿼리를 읽기 전용 계정의 새 접속으로 실제로 돌려 읽은 행을 센다
   for spec in "100 349" "6 385"; do
     set -- $spec
     ids=$(mariadb -N -e "SELECT GROUP_CONCAT(seq) FROM seq_$1_to_$2" crm 2>/dev/null)
     echo "SELECT COUNT(*), SUM(amount) FROM activity WHERE tenant_id IN ($ids);" > /tmp/.g_q.sql
     echo "SHOW SESSION STATUS LIKE 'Handler_read_rnd_next';" >> /tmp/.g_q.sql
     su -s /bin/sh nobody -c "timeout 12 mariadb -N crm" < /tmp/.g_q.sql > /tmp/.g_o 2>/dev/null
     rnd=$(awk '$1=="Handler_read_rnd_next"{print $2}' /tmp/.g_o | tail -1)
     want=$(mariadb -N crm -e "SELECT COUNT(*), SUM(amount) FROM activity WHERE tenant_id BETWEEN $1 AND $2" 2>/dev/null)
     got=$(head -1 /tmp/.g_o)
     [ "$got" = "$want" ] && [ -n "$rnd" ] && [ "$rnd" -lt 1000 ] || exit 1
   done;;
s) # 표와 인덱스와 행은 그대로다
   [ "$(mariadb -N crm -e "SELECT COUNT(*), SUM(tenant_id) FROM activity" 2>/dev/null | tr '\t' ':')" = "400000:$(mariadb -N crm -e "SELECT SUM(IF(seq<=380000, 1+seq%5, 6+seq%395)) FROM seq_1_to_400000")" ] || exit 1
   [ "$(mariadb -N -e "SELECT CONCAT(COUNT(*), ':', SUM(index_name IN ('PRIMARY','k_tenant'))) FROM (SELECT DISTINCT index_name FROM information_schema.statistics WHERE table_schema='crm' AND table_name='activity') x" 2>/dev/null)" = "2:2" ];;
p) v=$(mariadbd --user=mysql --help --verbose 2>/dev/null | awk '$1=="eq-range-index-dive-limit"{print $2}')
   [ -n "$v" ] && { [ "$v" = 0 ] || [ "$v" -ge 400 ]; };;
esac
"""
b.nt('고객사가 많은 팀의 대시보드만 느려졌다: 같은 쿼리인데 목록이 길어지자 표 전체를 읽는다',
     '`/opt/lab/team_dashboard.sh 팀이름` 은 `crm.team_tenants` 에서 팀의 고객사 번호를 모아 `crm.activity`(40만 건)의 건수와 금액을 `WHERE tenant_id IN (번호, 번호, ...)` 로 조회합니다(앱이 보내는 쿼리와 같은 모양이고 **앱 코드라서 고칠 수 없습니다**). `tenant_id` 에는 인덱스 `k_tenant` 가 있습니다.\n\n'
     '`alpha` 팀의 대시보드는 지금도 빠른데, 고객사가 더 많은 `beta` 팀은 어제까지 빨랐다가 오늘 갑자기 느려졌습니다. 두 팀을 직접 돌려 보며 서버가 읽는 행 수를 재서 원인을 찾으세요.\n\n'
     '**서버 쪽만** 고쳐서 고객사가 가장 많은 팀의 대시보드까지 인덱스로 적게 읽게 하세요. 표·인덱스·데이터는 그대로 두고, 서버를 다시 시작한 뒤에도 같아야 합니다. (채점은 읽기 전용 계정의 새 접속으로 목록이 긴 쿼리를 돌려 봅니다.)',
     '같은 쿼리인데 `IN` 목록의 길이만 다른 두 팀의 EXPLAIN 을 나란히 놓고 `type`·`rows` 가 어떻게 달라지는지, `rows` 숫자가 어디서 온 것인지(값마다 인덱스를 찔러 센 것인지, 통계로 짐작한 것인지) 생각해 보세요. 두 방식이 갈리는 지점을 정하는 서버 변수가 있습니다.',
     "/opt/lab/team_dashboard.sh alpha\n/opt/lab/team_dashboard.sh beta                                        # 느리다\n"
     "mariadb crm -e \"EXPLAIN SELECT COUNT(*) FROM activity WHERE tenant_id IN (100,101,102)\"         # 짧은 목록은 range\n"
     "mariadb -e \"SHOW GLOBAL VARIABLES LIKE 'eq_range_index_dive_limit'\"                           # 200\n"
     "mariadb -e \"SET GLOBAL eq_range_index_dive_limit=0\"\n"
     "printf '[mysqld]\\neq_range_index_dive_limit=0\\n' > /etc/mysql/mariadb.conf.d/75-dive.cnf\n/opt/lab/team_dashboard.sh beta\n\n"
     "# IN 목록의 값이 eq_range_index_dive_limit(기본 200) 개 이하면 서버는 값마다 인덱스를 직접 찔러 몇 행인지 세어 보고(index dive), 넘으면 찌르는 비용을 아끼려고 통계의 \"키 하나당 평균 행 수\"로 어림한다. "
     "이 표는 고객사 5곳이 38만 행을 차지해 평균이 키 하나당 1000행인데, beta 팀의 고객사는 작은 곳들(각 50행쯤)이라 실제로는 1만 2천 행인 것을 평균으로는 25만 행이라고 어림해 표 전체 읽기를 고른다(읽은 행 40만 대 1만 2천). "
     "0 으로 두면 목록이 얼마나 길든 값마다 인덱스를 찔러 본다(이 표에서 380개 목록으로 확인했다). 가장 큰 목록보다 큰 값(이 표에서는 400 이상)도 같은 효과다. SET GLOBAL 만 하면 재시작에 되돌아가므로 설정 파일에도 적는다. ANALYZE TABLE 은 이 문제를 풀지 못한다(통계는 이미 정확하다)",
     T4_SETUP,
     [chk('목록이 긴 팀의 쿼리가 새 접속에서 표 전체를 읽지 않고 결과도 맞다', grader(T4_G, 'q')),
      chk('표와 인덱스와 행은 그대로다', grader(T4_G, 's')),
      chk('서버를 다시 시작해도 같은 동작이다', grader(T4_G, 'p'))])

# ---------------------------------------------------------------- 5 얼어 있는 통계
SHIP_SQL = ("DROP DATABASE IF EXISTS ship; CREATE DATABASE ship; USE ship; "
            "CREATE TABLE parcels (id INT AUTO_INCREMENT PRIMARY KEY, route_code INT NOT NULL, tracking_no INT NOT NULL, pad CHAR(60) NOT NULL, KEY k_route (route_code), KEY k_track (tracking_no)) ENGINE=InnoDB STATS_PERSISTENT=1 STATS_AUTO_RECALC=0; "
            "INSERT INTO parcels (route_code, tracking_no, pad) SELECT seq, 0, REPEAT('a', 60) FROM seq_1_to_200000; "
            "CREATE TABLE scans (id INT AUTO_INCREMENT PRIMARY KEY, route_code INT NOT NULL, tracking_no INT NOT NULL, flag INT NOT NULL, KEY k_flag (flag)) ENGINE=InnoDB; "
            "INSERT INTO scans (route_code, tracking_no, flag) SELECT seq % 50, seq, seq % 1000 FROM seq_1_to_200000; ANALYZE TABLE parcels, scans; "
            # 지난밤 이관: 번호 체계를 바꾸며 두 열의 값을 다시 채웠다 (통계는 이관 전 그대로)
            "UPDATE parcels SET route_code = id % 50, tracking_no = id; "
            "DROP USER IF EXISTS 'nobody'@'localhost'; CREATE USER 'nobody'@'localhost' IDENTIFIED VIA unix_socket; GRANT SELECT ON ship.* TO 'nobody'@'localhost'; "
            "GRANT USAGE ON *.* TO 'nobody'@'localhost' IDENTIFIED VIA unix_socket WITH MAX_STATEMENT_TIME 20;")
T5_Q = "SELECT COUNT(*), SUM(LENGTH(p.pad)) FROM scans s JOIN parcels p ON p.route_code = s.route_code AND p.tracking_no = s.tracking_no WHERE s.flag = 7"
T5_REP = ("#!/bin/sh\n# 스캔 대비 택배 대조 보고서 (앱이 보내는 쿼리와 같다)\n"
          f"su -s /bin/sh nobody -c \"mariadb -N ship -e \\\"{T5_Q}\\\"\"\n")
T5_SETUP = DOWN + "; " + DBUP + "; " + sqlrun(SHIP_SQL) + "; " + FLUSHWAIT + "; " + put('/opt/lab/parcel_report.sh', T5_REP) + "; chmod 755 /opt/lab/parcel_report.sh"
T5_G = r"""case $1 in
q) ( echo "SHOW SESSION STATUS LIKE 'Handler_read_next';"; echo "$Q;"; echo "SHOW SESSION STATUS LIKE 'Handler_read_next';" ) > /tmp/.g_q.sql
   su -s /bin/sh nobody -c "timeout 12 mariadb -N ship" < /tmp/.g_q.sql > /tmp/.g_o 2>/dev/null
   a=$(awk '$1=="Handler_read_next"{print $2}' /tmp/.g_o | head -1); z=$(awk '$1=="Handler_read_next"{print $2}' /tmp/.g_o | tail -1)
   [ "$(sed -n 2p /tmp/.g_o | cut -f1)" = 200 ] && [ -n "$a" ] && [ -n "$z" ] && [ $((z - a)) -lt 20000 ];;
i) # 표·인덱스는 그대로이고 통계가 실제 값 분포를 반영한다 (Cardinality: k_track 은 거의 행 수만큼, k_route 는 50 안팎)
   r=$(mariadb -N ship -e "SELECT CONCAT(IFNULL(MAX(IF(index_name='k_track',cardinality,NULL)),0), ':', IFNULL(MAX(IF(index_name='k_route',cardinality,NULL)),0), ':', COUNT(DISTINCT index_name)) FROM information_schema.statistics WHERE table_schema='ship' AND table_name='parcels'" 2>/dev/null)
   tr=${r%%:*}; rest=${r#*:}; ro=${rest%%:*}; n=${rest#*:}
   [ "$n" = 3 ] && [ "${tr:-0}" -ge 100000 ] && [ "${ro:-99999}" -le 500 ] && [ "$(mariadb -N ship -e "SELECT COUNT(*) FROM parcels")" = 200000 ];;
a) mariadb -N ship -e "SHOW CREATE TABLE parcels" 2>/dev/null | grep -qi 'STATS_AUTO_RECALC=0' && exit 1; exit 0;;
esac
"""
T5_G = T5_G.replace('$Q', T5_Q)
b.nt('택배 대조 보고서가 어제부터 느리다: 인덱스는 그대로인데 엉뚱한 인덱스를 탄다',
     '`ship` 데이터베이스의 대조 보고서(`/opt/lab/parcel_report.sh`)가 어제까지 빨랐는데 오늘부터 20만 건 가까이 읽습니다. 쿼리는 아래 한 줄이고 **앱 코드라서 고칠 수 없습니다.**\n\n'
     '`SELECT COUNT(*), SUM(LENGTH(p.pad)) FROM scans s JOIN parcels p ON p.route_code = s.route_code AND p.tracking_no = s.tracking_no WHERE s.flag = 7`\n\n'
     '`parcels` 에는 `route_code` 와 `tracking_no` 인덱스가 둘 다 있고 지난밤 번호 체계 이관(두 열의 값을 다시 채우는 UPDATE)이 있었습니다. 표를 다시 설계하거나 인덱스를 바꾸지 말고, **서버가 계획을 세울 때 보는 숫자**를 바로잡아 이 쿼리가 읽는 항목을 2만 이하로 줄이세요.\n\n'
     '앞으로 이런 큰 변경이 또 있어도 통계가 스스로 따라올 수 있는 상태여야 하고, 표의 행·인덱스는 그대로 두어야 합니다. (채점은 읽기 전용 계정의 새 접속으로 쿼리를 돌려 서버가 읽은 항목을 셉니다.)',
     '`ANALYZE FORMAT=JSON` 으로 `parcels` 줄의 예상(`rows`)과 실제(`r_rows`)를 견주고, `SHOW INDEX FROM parcels` 의 Cardinality 가 실제 값 분포와 맞는지 보세요. 통계를 언제 다시 계산하는지 정하는 표 옵션도 `SHOW CREATE TABLE` 에 있습니다.',
     "/opt/lab/parcel_report.sh\nmariadb ship -e \"ANALYZE FORMAT=JSON SELECT COUNT(*) FROM scans s JOIN parcels p ON p.route_code=s.route_code AND p.tracking_no=s.tracking_no WHERE s.flag=7\\G\" | grep -E 'rows|key'\n"
     "mariadb ship -e \"SHOW INDEX FROM parcels\"                      # k_route Cardinality 가 20만, k_track 이 1~2 (이관 전 모양)\nmariadb ship -e \"SHOW CREATE TABLE parcels\\G\" | grep -i stats       # STATS_AUTO_RECALC=0\n"
     "mariadb ship -e \"ANALYZE TABLE parcels\"\nmariadb ship -e \"ALTER TABLE parcels STATS_AUTO_RECALC=DEFAULT\"\n/opt/lab/parcel_report.sh\n\n"
     "# 이관 전에는 route_code 가 번호마다 달라 거의 유일했고 tracking_no 는 전부 0 이었다. 통계(Cardinality)가 그 모양 그대로 얼어 있어서 서버는 \"k_route 로 찾으면 1행, k_track 은 20만 행\" 이라 믿고 k_route 를 고른다. "
     "이관 뒤 실제로는 route_code 가 50종류라 한 번 찾을 때 4천 행을 읽는다(실제 측정: 스캔 200건 × 4천 = 읽은 인덱스 항목 80만, ANALYZE TABLE 뒤에는 400). ANALYZE TABLE 로 통계를 다시 계산하면 계획이 바로 k_track 으로 돌아온다. "
     "표 옵션 STATS_AUTO_RECALC=0 은 \"변경이 쌓여도 통계를 자동으로 다시 계산하지 않는다\" 는 뜻이라 누군가 부하를 줄이려 꺼 둔 것이고, 기본값으로 돌려 두면 표의 대부분을 바꾸는 변경이 있은 뒤 백그라운드에서(변경 직후가 아니라 10초쯤 지나서) 통계가 다시 계산된다(실측). "
     "그 사이에는 낡은 통계가 남을 수 있으므로 대량 변경 직후에 쿼리가 바로 돌면 ANALYZE TABLE 을 같이 돌리는 것이 확실하다",
     T5_SETUP,
     [chk('보고서 쿼리가 새 접속에서 읽는 인덱스 항목이 적고 결과가 맞다', grader(T5_G, 'q')),
      chk('표의 행과 인덱스는 그대로이고 통계가 실제 값 분포를 반영한다', grader(T5_G, 'i')),
      chk('대량 변경 뒤에 통계가 스스로 다시 계산될 수 있는 표 설정이다', grader(T5_G, 'a'))])

# ---------------------------------------------------------------- 6 릴리스 ALTER 가려내기
PC_DDL = ("CREATE TABLE pc (id INT AUTO_INCREMENT PRIMARY KEY, zip CHAR(5) NOT NULL, qty INT NOT NULL, note VARCHAR(60) NOT NULL, label VARCHAR(40) NULL, "
          "status ENUM('new','sent','done') NOT NULL, memo TEXT, created DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP, KEY k_zip (zip)) ENGINE=InnoDB")
MIGS = [
    ("r1", "ALTER TABLE ship.parcels ADD COLUMN coupon_id INT NULL;"),
    ("r2", "ALTER TABLE ship.parcels ADD KEY k_created (created);"),
    ("r3", "ALTER TABLE ship.parcels MODIFY note VARCHAR(80) NOT NULL;"),
    ("r4", "ALTER TABLE ship.parcels MODIFY status ENUM('new','lost','sent','done') NOT NULL;"),
    ("r5", "ALTER TABLE ship.parcels ADD FULLTEXT KEY ft_memo (memo);"),
    ("r6", "ALTER TABLE ship.parcels MODIFY label VARCHAR(40) NOT NULL DEFAULT 'x';"),
    ("r7", "ALTER TABLE ship.parcels MODIFY note VARCHAR(63) NOT NULL;"),
]
T6_SQL = ("DROP DATABASE IF EXISTS ship; CREATE DATABASE ship; USE ship; " + PC_DDL.replace('TABLE pc', 'TABLE parcels') + "; "
          "INSERT INTO parcels (zip, qty, note, label, status, memo) SELECT LPAD(seq % 90000, 5, '0'), seq % 50, REPEAT('n', 20), 'l', 'new', 'm' FROM seq_1_to_3000;")
T6_SETUP = (DOWN + "; " + DBUP + "; " + sqlrun(T6_SQL) + "; mkdir -p /opt/lab/release /srv/lab; chmod 777 /srv/lab; "
            + "; ".join(put(f'/opt/lab/release/{n}.sql', f"-- 이번 릴리스 {n}\n{s}\n") for n, s in MIGS))
# 채점기가 가진 문장(학습자가 파일을 고쳐도 영향 없음)을 새 임시 표에 하나씩 돌려, 서버가 INSTANT 나 INPLACE+LOCK=NONE 을 받아 주는지로 쓰기를 막는 것을 가려낸다
T6_STMTS = "\n".join(f"{n}|{s}" for n, s in MIGS)
T6_G = r"""T=$(date +%s%N)
DB=lab_chk_$T
M="mariadb -N --default-character-set=utf8mb4"
cleanup() { $M -e "DROP DATABASE IF EXISTS $DB" >/dev/null 2>&1; }
cat > /tmp/.g_stmts <<'EOF'
@@STMTS@@
EOF
: > /tmp/.g_exp
while IFS='|' read -r n s; do
  [ -n "$n" ] || continue
  cls=block
  for alg in "INSTANT:instant" "INPLACE, LOCK=NONE:online"; do
    a=${alg%%:*}; c=${alg##*:}
    $M -e "DROP DATABASE IF EXISTS $DB; CREATE DATABASE $DB; USE $DB; @@DDL@@; INSERT INTO pc (zip,qty,note,label,status,memo) SELECT LPAD(seq,5,'0'), seq, 'n', 'l', 'new', 'm' FROM seq_1_to_20" </dev/null >/dev/null 2>&1 || { cleanup; exit 1; }
    q=$(echo "$s" | sed "s/ship\.parcels/$DB.pc/; s/;\$//")
    if $M -e "ALTER TABLE ${q#ALTER TABLE }, ALGORITHM=$a" </dev/null >/dev/null 2>&1; then cls=$c; break; fi
  done
  [ $cls = block ] && echo "$n" >> /tmp/.g_exp
done < /tmp/.g_stmts
cleanup
f=/srv/lab/blocking.txt
[ -f "$f" ] || exit 1
sed -e 's/\r$//' -e 's#.*/##' -e 's/\.sql$//' -e 's/^[[:space:]]*//' -e 's/[[:space:]]*$//' "$f" | grep -v '^$' | sort -u > /tmp/.g_got
sort -u /tmp/.g_exp | cmp -s - /tmp/.g_got
"""
T6_G = T6_G.replace('@@STMTS@@', T6_STMTS).replace('@@DDL@@', PC_DDL)
b.nt('이번 릴리스의 ALTER 일곱 개 중 서비스의 쓰기를 막는 것은 어느 것인가',
     '이번 릴리스에는 `ship.parcels` 에 거는 `ALTER TABLE` 이 일곱 개 있고 파일 하나에 하나씩 `/opt/lab/release/r1.sql` ~ `r7.sql` 에 들어 있습니다. 택배 서비스는 배포하는 동안에도 `parcels` 에 계속 쓰므로, 일곱 개 중 **쓰기를 막게 되는 것**을 미리 가려내 따로 점검 시간에 돌려야 합니다.\n\n'
     '"쓰기를 막는다" 는 서버가 표를 복사하거나 쓰기를 잠가야 하는 변경이라서, 표를 건드리지 않는 즉시 변경(`INSTANT`)도 쓰기를 받으며 만드는 변경(`INPLACE`, `LOCK=NONE`)도 **받아 주지 않는** 것을 뜻합니다. '
     '서버의 판정으로 가려내세요(운영 표 `ship.parcels` 가 아니라 사본에서 시험해도 됩니다). 막는 것의 파일 이름(`r3` 처럼 확장자 없이)을 한 줄에 하나씩 `/srv/lab/blocking.txt` 에 적으면 됩니다. 채점은 같은 문장을 새 표에서 서버에 직접 돌려 정답을 만듭니다.',
     '서버에게 직접 물어볼 수 있습니다. 사본 표에서 ALTER 에 방식 지정(`ALGORITHM`, `LOCK`)을 붙여 돌리면, 받아 주면 조용히 끝나고 받아 주지 않으면 이유와 함께 오류로 알려 줍니다. 한 문장을 시험할 때마다 사본을 처음 모양으로 되돌려야 앞 문장의 결과가 섞이지 않습니다.',
     "mariadb ship -e \"CREATE TABLE trial LIKE parcels\"\n"
     "for n in 1 2 3 4 5 6 7; do\n  s=$(tail -1 /opt/lab/release/r$n.sql | sed 's/ship\\.parcels/ship.trial/; s/;$//')\n  mariadb ship -e \"DROP TABLE trial; CREATE TABLE trial LIKE parcels\"\n"
     "  mariadb ship -e \"${s}, ALGORITHM=INSTANT\" 2>/dev/null && { echo \"r$n 즉시\"; continue; }\n  mariadb ship -e \"DROP TABLE trial; CREATE TABLE trial LIKE parcels\"\n"
     "  mariadb ship -e \"${s}, ALGORITHM=INPLACE, LOCK=NONE\" 2>&1 | tail -1 && echo \"r$n 위 줄이 판정\"\ndone\n"
     "printf 'r3\\nr4\\nr5\\n' > /srv/lab/blocking.txt\n\n"
     "# 실제 MariaDB 10.6 판정: r1(열 추가)·r7(note 를 60→63자) 은 INSTANT, r2(인덱스 추가)·r6(NULL 허용을 NOT NULL 로, 표를 다시 만들지만 쓰기를 받으며) 는 INPLACE+LOCK=NONE, "
     "r3(note 60→80자)은 \"Cannot change column type\" 으로 INPLACE 가 거절돼 표를 복사해야 하고, r4(ENUM 값을 가운데에 끼워 넣어 순서가 바뀜)도 같은 이유로 복사, r5(FULLTEXT 인덱스)는 \"Fulltext index creation requires a lock\" 이라 LOCK=NONE 이 거절된다. "
     "r3 과 r7 은 비슷해 보이지만 utf8mb4 에서 VARCHAR 의 길이를 저장하는 바이트 수가 255바이트(60자=240바이트, 63자=252바이트, 80자=320바이트) 를 넘는지로 갈린다. "
     "ENUM 은 값을 끝에 덧붙이면 INSTANT 이지만 가운데에 끼우면 복사한다",
     T6_SETUP,
     [chk('쓰기를 막는 ALTER 만 정확히 적혀 있다', grader(T6_G))])

# ---------------------------------------------------------------- 객관식·빈칸·순서
b.choice('삭제를 많이 한 큰 표를 서비스가 쓰는 동안 OPTIMIZE TABLE 하면',
         '`orders` 는 InnoDB 표이고 서비스가 계속 주문을 저장합니다. 오래된 주문을 대량으로 지운 뒤 디스크를 돌려받으려고 `OPTIMIZE TABLE orders` 를 돌리려는데, 그동안 주문 저장이 어떻게 될지 걱정입니다. MariaDB 10.6 에서 이 명령의 출력에는 `Table does not support optimize, doing recreate + analyze instead` 라는 줄이 나옵니다. 이때 서버가 하는 일로 맞는 것은?',
         '그 안내 문구가 말하는 "다시 만든다(recreate)" 가 앞에서 본 ALTER 의 어떤 방식에 해당하는지 떠올려 보세요.',
         ['표를 다시 만드는 온라인 변경이라 그동안 들어온 쓰기는 변경 기록에 쌓았다가 반영한다',
          '표 전체에 쓰기 잠금을 걸고 처음부터 끝까지 복사하므로 끝날 때까지 주문 저장이 멈춘다',
          '인덱스 페이지만 정리하고 데이터 파일은 그대로 두므로 디스크 사용량은 줄어들지 않는다',
          '지원하지 않는 명령이라서 아무 일도 하지 않고 곧바로 끝나므로 쓰기에는 영향이 없다'], 0,
         'InnoDB 에서 `OPTIMIZE TABLE` 은 `ALTER TABLE ... FORCE` 와 같이 표를 다시 만드는 변경으로 바뀌고(위 안내 문구가 그 뜻), 이 변경은 INPLACE 방식이라 만드는 동안 들어온 쓰기를 변경 기록에 쌓아 두었다가 끝에 반영합니다. '
         '실제 MariaDB 10.6 에서 50만 건 표에 초당 약 200건을 저장하는 앱을 돌려 두고 `OPTIMIZE TABLE` 을 세 번 했을 때 앱의 저장 사이 가장 긴 공백이 0.2~0.3초였고, 같은 표를 `ALTER TABLE ... FORCE, ALGORITHM=COPY` 로 다시 만들 때는 1.0~1.3초였습니다. '
         '다만 시작과 끝에 짧은 메타데이터 잠금이 필요해서 오래 열린 트랜잭션이 있으면 그 뒤로 줄이 서는 것은 일반 ALTER 와 같고, 이 세트 2번의 변경 기록 한도(innodb_online_alter_log_max_size)도 같이 적용됩니다. '
         '표를 다시 만들기 때문에 지운 행이 있던 공간은 줄어들고 통계(ANALYZE)도 새로 만들어집니다.')
b.fill('표를 다시 만드는 변경만 거절하는 ALGORITHM 값',
       '배포 스크립트의 `ALTER` 가 실수로 표 전체를 다시 만드는 변경이면 서버가 실행하지 않고 오류를 내게 하고 싶습니다. 열 추가 같은 즉시 변경과 인덱스를 새로 만드는 제자리 변경은 허용하되, 표를 다시 만들어야 하는 변경(열 타입 변경, NULL 허용을 NOT NULL 로 바꾸는 변경 등)은 오류로 거절하는 값입니다. 빈칸에 알맞은 값을 고르세요.',
       '표를 만드는 방식 이름들을 하나씩 떠올려 보고, 인덱스 추가를 받아 주는지·표를 다시 만드는 제자리 변경을 받아 주는지로 걸러 보세요.',
       'ALTER TABLE orders ADD KEY k_zip (zip), ALGORITHM={0};', ['NOCOPY', 'INPLACE', 'INSTANT', 'COPY', 'DEFAULT'], [0],
       '`NOCOPY` 는 표를 복사하거나 다시 만들지 않는 방식(INSTANT 거나, 인덱스 추가처럼 INPLACE 이지만 표를 다시 만들지 않는 것)만 받아 줍니다. MariaDB 10.6 에서 확인했습니다: `ADD KEY`·`ADD COLUMN` 은 통과, `MODIFY ... NOT NULL DEFAULT ...`(표를 다시 만드는 INPLACE)와 `FULLTEXT` 인덱스 추가는 `ERROR 1845 ... ALGORITHM=NOCOPY is not supported for this operation`, 열 타입 변경은 `ERROR 1846 ... Cannot change column type` 로 거절됩니다. '
       '`INPLACE` 는 표를 다시 만드는 제자리 변경도 받아 주고, `INSTANT` 는 인덱스 추가도 거절하며(메타데이터만 바꾸는 변경만 허용), `COPY` 는 항상 복사하고, `DEFAULT` 는 서버가 알아서 고릅니다.')
b.order('쓰기가 계속되는 큰 표에 인덱스를 추가하는 점검 순서',
        '주문이 계속 저장되는 큰 표 `orders` 에 인덱스 하나를 서비스 중에 더하려고 합니다. 아래 점검과 작업을 순서대로 놓으세요. 먼저 운영 표와 같은 구조의 사본에서 서버가 이 방식을 허락하는지 시험하고, 운영 표에 손대기 전에 시험을 끝냅니다. '
        '열려 있는 긴 트랜잭션 확인은 값이 금방 낡으므로 운영 표 변경 바로 직전의 마지막 점검이어야 합니다. 사본은 모든 일이 끝난 뒤 마지막에 정리합니다.',
        '각 단계가 앞 단계의 결과를 필요로 하는지 하나씩 따져 보세요.',
        ['사본 표를 지운다',
         '운영 표를 잡고 있는 열린 긴 트랜잭션이 없는지 innodb_trx 로 확인한다',
         '사본에서 허락된 것과 같은 문장을 운영 표에 실행한다',
         '운영 표와 같은 구조의 사본 표를 만든다 (CREATE TABLE ... LIKE)',
         '사본에서 ALGORITHM=INPLACE, LOCK=NONE 을 붙여 같은 ALTER 를 먼저 실행해 본다',
         '실행하는 동안과 끝난 뒤 쓰기 앱의 오류·지연이 없었는지 확인한다'], [3, 4, 1, 2, 5, 0],
        '사본 만들기 → 사본에서 시험 → 열린 트랜잭션 확인 → 운영 표에 같은 문장 실행 → 쓰기 앱 확인 → 사본 정리입니다. 시험은 운영 표에 손대기 전에 끝나야 하므로 사본에서 먼저 하고, 열린 트랜잭션 확인은 ALTER 가 메타데이터 잠금을 기다리는 동안 뒤의 쿼리까지 줄이 서는 사고를 피하려는 것이라 실행 직전에 해야 값이 맞습니다. '
        '시험에서 서버가 거절하면(이 세트 6번처럼 LOCK=NONE 이 안 되는 변경) 운영 표에 실행하지 않고 점검 시간으로 미룹니다. 사본 정리는 시험·실행·확인이 모두 끝난 뒤에 합니다.')

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import plain
plain(b, {
    6: '''# 일곱 문장을 읽는다
cat /opt/lab/release/*.sql

# 문장마다 새 사본(trial)을 만들고, 끝에 ALGORITHM=INPLACE, LOCK=NONE 을 붙여 돌린다. 오류가 나면 쓰기를 막는 변경이다
mariadb ship -e 'CREATE OR REPLACE TABLE trial LIKE parcels; ALTER TABLE trial ADD COLUMN coupon_id INT NULL, ALGORITHM=INPLACE, LOCK=NONE'
mariadb ship -e 'CREATE OR REPLACE TABLE trial LIKE parcels; ALTER TABLE trial ADD KEY k_created (created), ALGORITHM=INPLACE, LOCK=NONE'

# r3, r4, r5 는 거절된다
mariadb ship -e 'CREATE OR REPLACE TABLE trial LIKE parcels; ALTER TABLE trial MODIFY note VARCHAR(80) NOT NULL, ALGORITHM=INPLACE, LOCK=NONE'
mariadb ship -e "CREATE OR REPLACE TABLE trial LIKE parcels; ALTER TABLE trial MODIFY status ENUM('new','lost','sent','done') NOT NULL, ALGORITHM=INPLACE, LOCK=NONE"
mariadb ship -e 'CREATE OR REPLACE TABLE trial LIKE parcels; ALTER TABLE trial ADD FULLTEXT KEY ft_memo (memo), ALGORITHM=INPLACE, LOCK=NONE'

# r6, r7 은 조용히 끝난다
mariadb ship -e "CREATE OR REPLACE TABLE trial LIKE parcels; ALTER TABLE trial MODIFY label VARCHAR(40) NOT NULL DEFAULT 'x', ALGORITHM=INPLACE, LOCK=NONE"
mariadb ship -e 'CREATE OR REPLACE TABLE trial LIKE parcels; ALTER TABLE trial MODIFY note VARCHAR(63) NOT NULL, ALGORITHM=INPLACE, LOCK=NONE'

# 거절된 셋을 적는다
echo r3 > /srv/lab/blocking.txt
echo r4 >> /srv/lab/blocking.txt
echo r5 >> /srv/lab/blocking.txt

# 즉시 변경(INSTANT)이 되는 문장은 ALGORITHM=INPLACE 도 받아 주므로 한 번만 시험하면 된다. r3 과 r7 은 비슷해 보이지만 길이를 저장하는 바이트 수가 바뀌느냐로 갈린다: utf8mb4 에서 60자는 240바이트, 63자는 252바이트로 255 이하라 그대로이고, 80자는 320바이트라 표를 복사한다. ENUM 은 값을 끝에 덧붙이면 즉시 끝나지만 가운데에 끼우면 순서가 바뀌어 복사한다. FULLTEXT 인덱스는 만드는 동안 쓰기를 잠근다''',
})

if __name__ == '__main__':
    preview(b)
