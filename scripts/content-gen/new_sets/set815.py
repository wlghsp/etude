import sys, os, base64; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 815: MariaDB 표·인덱스 실습 4 (단원 46 "SQL 4 · 테이블과 인덱스" 의 네 번째 실습 짝). 방향(사용자 결정): SQL 을 쓰는 연습이 아니라 서버의 실제 상태(통계·설정·ANALYZE 출력·표 정의)를 읽고
# 가장 작은 변경을 고르는 판단 훈련. 주제: 데이터가 쏠린 뒤 느려진 쿼리와 계획을 바꾸는 통계, 쓰기가 계속되는 큰 표를 안전하게 바꾸기.
# 비교한 세트(데이터베이스 분야 터미널·퀴즈 전체를 질의로 확인 + 단원 46 퀴즈 164·334·369·371·505·506·525·526·560·561 + 실습 짝 747·773·802 + 형제 세트 set794~814 가운데 읽힌 것):
#  - 505(EXPLAIN 읽기·함수/계산/문자열-숫자 비교·Using index 개념 퀴즈), 506(슬로우 로그·ANALYZE 로 고치기 전 값 기록·복합 인덱스·OR·ANALYZE TABLE 낡은 통계(n_rows)),
#    561(ALGORITHM 지정·INT→BIGINT LOCK=NONE 거절·COPY·인덱스 추가), 747(자료형·FK·겹치는/안 쓰는 인덱스 정리·접두 인덱스·생성 열·JOIN 열 자료형),
#    773(JOIN 열 문자 집합·ORDER BY LIMIT 오판·index_merge=off·DISABLE KEYS/IGNORED·복합 인덱스 가운데 열), 802(old_alter_table·ERROR 1799·FORCE INDEX·eq_range_index_dive_limit·
#    STATS_AUTO_RECALC=0 로 얼어 있는 인덱스 통계·릴리스 ALTER 일곱 개 분류·OPTIMIZE TABLE 객관식), 768·801(서버 상태), 810(복제).
#  - histogram_size·히스토그램·optimizer_use_condition_selectivity·ANALYZE ... PERSISTENT FOR COLUMNS·mysql.column_stats·ANALYZE FORMAT=JSON 의 filtered/r_filtered·VARCHAR 길이 한계(255바이트)·
#    ALGORITHM=INSTANT 로 열 길이 늘리기·덮는(covering) 인덱스를 실측(Innodb_buffer_pool_read_requests)으로 고치는 터미널은 어디에도 없다(질의·파일 검색으로 확인).
# 이 세트의 새 각도 (앱 쿼리는 고칠 수 없다고 가정, 채점은 서버가 읽은 숫자·EXPLAIN·표 정의):
#  1 한 값이 0.1% 인 인덱스 없는 열 때문에 JOIN 순서가 틀어져 느려졌다: 인덱스 통계(802:5·773:2)가 아니라 열 히스토그램이 없는 경우. 일반 ANALYZE TABLE 은 히스토그램을 만들지 않는다
#  2 히스토그램은 있는데 계획이 그대로다: 옛 가이드의 optimizer_use_condition_selectivity=2 가 설정 파일에 있어 통계를 무시한다(802:1·773:3 과 변수가 다르고 원인 진단이 통계 쪽에서 설정 쪽으로 옮겨 간다)
#  3 ANALYZE FORMAT=JSON 을 읽어 "예상(filtered)과 실제(r_filtered)가 크게 다른" 조건을 오차 큰 순서로 가려낸다(채점은 같은 쿼리를 서버에서 다시 ANALYZE 해 순서를 계산)
#  4 보고서 쿼리를 인덱스만으로 답하게(덮는 인덱스) 만들되 앞부분이 같은 기존 인덱스를 남기지 않는다(747:4 는 겹치는 인덱스 정리, 505 는 Using index 개념 퀴즈, 이쪽은 실측 + 쓰기 비용)
#  5 쓰기가 계속되는 표의 VARCHAR 를 늘리되 멈추지 않는 가장 긴 길이: utf8mb4 에서 63 은 INSTANT, 64 부터는 길이 칸이 커져 표를 복사한다(802·561 은 열 추가·인덱스 추가·INT→BIGINT)
#  6 가입이 계속되는 표에 파생(생성) 열과 인덱스를 멈춤 없이 더하기: STORED 는 복사(COPY)라 쓰기가 멈추고 VIRTUAL 은 INSTANT, 열 추가와 인덱스 추가를 한 문장에 합치면 LOCK=NONE 거절이라 둘로 나눈다
#    (747:7 은 같은 생성 열을 한 문장으로 만드는 쓰기 없는 표 과제이고, 이쪽은 쓰기가 계속되는 표에서 거절 이유 셋(STORED·합친 문장)을 읽고 나눠 하는 판단이다)
# 객관식(ANALYZE FORMAT=JSON 의 filtered 100 / r_filtered 0.2 읽기), 빈칸(히스토그램만 수집하는 ANALYZE 문), 순서(계획이 틀어졌을 때 점검 순서)
# 채점: 학습자 SQL 은 실행하지 않는다. 채점기가 정한 앱 쿼리를 서버에서 돌려 Handler 읽기 수·EXPLAIN·ANALYZE 출력·information_schema·설정 변수로 결과 상태만 읽고, 기대값은 채점 때 서버에서 계산한다
# (학습자가 읽거나 쓸 수 있는 파일에 두지 않는다). 쓰기 앱의 멈춤은 앱이 남긴 행의 시각 간격과 표 번호(복사하면 새로 매겨진다)로 잰다. 서버는 이미지 기본값대로 127.0.0.1 과 유닉스 소켓만 연다
# (이 세트는 bind-address 를 건드리지 않고 5번 채점은 열려 있는 포트를 확인한다).

def put(path, text):
    return f"echo {base64.b64encode(text.encode()).decode()} | base64 -d > {path}"

LABCNF = '/etc/mysql/mariadb.conf.d/70-lab.cnf'
DOWN = ("pkill -f '^mariadb -e CALL' >/dev/null 2>&1; mariadb-admin shutdown >/dev/null 2>&1; "
        "for i in $(seq 1 60); do mariadb-admin ping >/dev/null 2>&1 || break; sleep 0.5; done; pkill mariadbd >/dev/null 2>&1; pkill mysqld_safe >/dev/null 2>&1; sleep 0.5; "
        "[ -d /var/tmp/.mycnf815 ] || cp -a /etc/mysql /var/tmp/.mycnf815; rm -rf /etc/mysql; cp -a /var/tmp/.mycnf815 /etc/mysql; "
        "rm -rf /opt/lab /srv/lab /tmp/.g_* /tmp/.g.sh /tmp/off.txt; mkdir -p /opt/lab /srv/lab; chmod 755 /opt/lab /srv/lab")
def cfg(text): return put(LABCNF, "[mysqld]\n" + text)
def sqlrun(sql):
    """긴 SQL 을 파일로 풀어 한 번에 실행하고 지운다 (셸 따옴표가 겹치지 않게)"""
    return put('/srv/.lab_setup.sql', sql) + "; mariadb --default-character-set=utf8mb4 < /srv/.lab_setup.sql; rm -f /srv/.lab_setup.sql"
def grader(code, args=''):
    """긴 채점 스크립트는 파일로 풀어 실행하고 지운다 (셸 따옴표가 겹치지 않게)"""
    return put('/tmp/.g.sh', code) + f"; sh /tmp/.g.sh {args}; r=$?; rm -f /tmp/.g.sh /tmp/.g_*; [ $r = 0 ]"
FLUSHWAIT = ("mariadb -e 'SET GLOBAL innodb_max_dirty_pages_pct=0; SET GLOBAL innodb_max_dirty_pages_pct_lwm=0.001; SET GLOBAL innodb_io_capacity=4000; SET GLOBAL innodb_io_capacity_max=8000'; "
             "for i in $(seq 1 80); do d=$(mariadb -N -e \"SHOW GLOBAL STATUS LIKE 'Innodb_buffer_pool_pages_dirty'\" | cut -f2); [ \"${d:-9999}\" -lt 300 ] && break; sleep 0.5; done; "
             "mariadb -e 'SET GLOBAL innodb_max_dirty_pages_pct=90; SET GLOBAL innodb_max_dirty_pages_pct_lwm=0; SET GLOBAL innodb_io_capacity=200; SET GLOBAL innodb_io_capacity_max=2000'")
def WRITER(proc): return f"(setsid mariadb -e 'CALL {proc}()' </dev/null >/dev/null 2>&1 &); sleep 1.5"
def WPROC(db, tbl, cols, vals):
    return (f"\nDELIMITER //\nCREATE PROCEDURE {db}.{tbl}_writer() BEGIN\n DECLARE CONTINUE HANDLER FOR SQLEXCEPTION DO SLEEP(0.05);\n LOOP\n"
            f"  INSERT INTO {db}.{tbl} ({cols}) VALUES ({vals});\n  DO SLEEP(0.004);\n END LOOP;\nEND//\nDELIMITER ;\n")

b = SetBuilder(815, 'MariaDB 표·인덱스 실습 4: 데이터가 쏠린 뒤 느려진 쿼리와 큰 표 바꾸기 — 열 히스토그램, 통계를 무시하는 설정, ANALYZE 읽기, 덮는 인덱스, 멈추지 않는 열 길이 변경, 쓰기 중인 표의 파생 열',
               '데이터가 쏠리거나 표가 커진 뒤에 느려진 쿼리를 EXPLAIN 한 줄이 아니라 서버가 실제로 읽은 숫자로 진단합니다. 인덱스 없는 열의 값이 한쪽으로 쏠려 JOIN 순서가 틀어졌을 때 히스토그램을 수집해 계획을 바꾸고, 통계가 있는데도 계획이 그대로일 때 통계를 무시하는 서버 설정을 찾습니다. '
               'ANALYZE FORMAT=JSON 에서 예상과 실제가 크게 어긋난 조건을 읽어 내고, 보고서 쿼리를 덮는 인덱스로 고치면서 앞부분이 겹치는 인덱스는 남기지 않으며, 쓰기가 계속되는 표의 VARCHAR 를 서비스를 멈추지 않고 가장 길게 늘리는 경계와, 파생(생성) 열과 인덱스를 멈춤 없이 더하는 방법(STORED·VIRTUAL, 한 문장으로 합치면 거절)을 서버의 거절 메시지로 찾습니다. 앱 쿼리는 고칠 수 없다고 가정합니다.',
               'linux-db', '데이터베이스', 46, 90, '📊',
               [{"title": "히스토그램 기반 통계", "url": "https://mariadb.com/kb/en/histogram-based-statistics/"}, {"title": "엔진 독립 통계", "url": "https://mariadb.com/kb/en/engine-independent-table-statistics/"},
                {"title": "ANALYZE FORMAT=JSON", "url": "https://mariadb.com/kb/en/analyze-format-json/"}, {"title": "서버 시스템 변수", "url": "https://mariadb.com/kb/en/server-system-variables/"},
                {"title": "덮는 인덱스", "url": "https://mariadb.com/kb/en/covering-indexes/"}, {"title": "InnoDB 온라인 DDL 개요", "url": "https://mariadb.com/kb/en/innodb-online-ddl-overview/"}, {"title": "생성(파생) 열", "url": "https://mariadb.com/kb/en/generated-columns/"}], 815)

# ---------------------------------------------------------------- 1 열 히스토그램: 한 값이 0.1% 인 인덱스 없는 열
T1_SQL = ("DROP DATABASE IF EXISTS support; CREATE DATABASE support; USE support; "
          "CREATE TABLE agents (id INT PRIMARY KEY, region CHAR(8) NOT NULL, name VARCHAR(30) NOT NULL) ENGINE=InnoDB; "
          "INSERT INTO agents SELECT seq, ELT(1 + seq % 4, 'north', 'south', 'east', 'west'), CONCAT('agent', seq) FROM seq_1_to_20000; "
          "CREATE TABLE tickets (id INT AUTO_INCREMENT PRIMARY KEY, agent_id INT NOT NULL, severity VARCHAR(10) NOT NULL, created_at DATETIME NOT NULL, body VARCHAR(100) NOT NULL, KEY k_agent (agent_id), KEY k_created (created_at)) ENGINE=InnoDB; "
          "INSERT INTO tickets (agent_id, severity, created_at, body) SELECT 1 + seq % 20000, IF(seq % 1000 = 7, 'critical', ELT(1 + seq % 3, 'low', 'mid', 'high')), '2026-01-01' + INTERVAL seq MINUTE, REPEAT('x', 60) FROM seq_1_to_400000; "
          "ANALYZE TABLE agents, tickets;")
T1_G = r"""M="mariadb -N"
APP="SELECT a.region, COUNT(*) AS n, MAX(t.id) AS last_id FROM support.tickets t JOIN support.agents a ON a.id = t.agent_id WHERE t.severity = 'critical' AND t.created_at >= '2026-03-01' GROUP BY a.region"
case $1 in
1) timeout 12 $M -e "FLUSH STATUS; $APP; SHOW SESSION STATUS LIKE 'Handler_read_key'" > /tmp/.g_h 2>/dev/null
   k=$(tail -1 /tmp/.g_h | cut -f2); [ "${k:-999999}" -le 5000 ];;
2) exp=$(timeout 12 $M -e "SELECT CONCAT(COUNT(*), ':', MAX(id)) FROM support.tickets WHERE severity='critical' AND created_at >= '2026-03-01'" 2>/dev/null)
   got=$(timeout 12 $M -e "SELECT CONCAT(SUM(n), ':', MAX(last_id)) FROM ($APP) x" 2>/dev/null)
   [ -n "$exp" ] && [ "$exp" = "$got" ] && [ "${exp%%:*}" -gt 100 ];;
3) [ "$($M -e "SELECT CONCAT((SELECT COUNT(*) FROM support.tickets), ':', (SELECT COUNT(*) FROM support.agents), ':', (SELECT COUNT(*) FROM support.tickets WHERE severity='critical'))" 2>/dev/null)" = "400000:20000:400" ] \
   && [ "$($M -e "SELECT GROUP_CONCAT(DISTINCT index_name ORDER BY index_name) FROM information_schema.statistics WHERE table_schema='support' AND table_name='tickets'" 2>/dev/null)" = "k_agent,k_created,PRIMARY" ];;
esac
"""
b.nt('중요 티켓 월간 집계가 지난주부터 느리다: 쿼리도 인덱스도 그대로인데',
     '고객지원 시스템이 `support` 데이터베이스에 보내는 월간 집계 쿼리가 있습니다. **앱 코드라서 고칠 수 없습니다.**\n\n'
     '`SELECT a.region, COUNT(*), MAX(t.id) FROM tickets t JOIN agents a ON a.id = t.agent_id WHERE t.severity = \'critical\' AND t.created_at >= \'2026-03-01\' GROUP BY a.region`\n\n'
     '`tickets` 는 40만 건이고 `severity`(low·mid·high·critical)에는 인덱스가 없습니다. critical 은 전체의 0.1% 뿐입니다. 지난주 데이터를 대량으로 이관한 뒤부터 이 쿼리가 몇 배 느려졌습니다. '
     '`ANALYZE FORMAT=JSON` 으로 이 쿼리를 실행해 예상과 실제를 비교해 보고, **서버가 이 조건의 분포를 알게 해서** 계획이 바뀌도록 고치세요. 인덱스를 새로 만들거나 표를 바꾸는 방법은 쓰지 않고, 데이터와 인덱스는 그대로 둡니다.\n\n'
     '(채점은 이 앱 쿼리를 서버에서 돌려 읽은 인덱스 항목 수를 봅니다. 결과도 그대로여야 합니다.)',
     '`ANALYZE FORMAT=JSON` 출력에서 표마다 `filtered`(예상)와 `r_filtered`(실제)를 비교하세요. 서버가 열의 값 분포를 저장해 두는 곳이 있는지 찾아보고, 일반 `ANALYZE TABLE` 이 그곳을 채우는지도 확인하세요.',
     "mariadb support -e \"ANALYZE FORMAT=JSON SELECT a.region, COUNT(*), MAX(t.id) FROM tickets t JOIN agents a ON a.id = t.agent_id WHERE t.severity = 'critical' AND t.created_at >= '2026-03-01' GROUP BY a.region\" | sed 's/\\\\n/\\n/g' | grep -E 'table_name|\"filtered\"|r_filtered|attached'\n"
     "mariadb -e \"SELECT table_name, column_name, hist_size, hist_type FROM mysql.column_stats WHERE db_name='support'\"     # 비어 있다\n"
     "mariadb support -e \"ANALYZE TABLE tickets PERSISTENT FOR COLUMNS (severity) INDEXES ()\"\n"
     "mariadb -e \"SELECT table_name, column_name, hist_size, hist_type FROM mysql.column_stats WHERE db_name='support'\"     # severity 에 DOUBLE_PREC_HB 254\n"
     "mariadb support -e \"EXPLAIN SELECT a.region, COUNT(*), MAX(t.id) FROM tickets t JOIN agents a ON a.id = t.agent_id WHERE t.severity = 'critical' AND t.created_at >= '2026-03-01' GROUP BY a.region\"\n\n"
     "# 처음에는 서버가 severity 의 분포를 몰라 tickets 에서 절반쯤 통과한다고(filtered 50) 보고, agents 를 먼저 읽은 뒤 담당 상담원의 티켓을 인덱스로 2만 번 찾아간다. 실제로는 0.08% 만 통과한다(r_filtered 0.08). "
     "일반 ANALYZE TABLE 은 인덱스 통계만 갱신하고 인덱스 없는 열의 통계는 만들지 않는다. PERSISTENT FOR COLUMNS (열) INDEXES () 로 그 열만 수집하면 mysql.column_stats 에 값 개수와 히스토그램이 저장되어 서버가 예상을 0.4 까지 줄이고 tickets 를 먼저 읽는 계획을 고른다. "
     "histogram_size 의 기본값은 10.6 에서 254 라서 따로 켤 필요가 없다(0 이면 히스토그램은 만들어지지 않고 값 개수 같은 통계만 저장되어 예상이 12 정도로만 줄어든다). 열을 정하지 않고 PERSISTENT FOR ALL 로 모두 수집해도 같은 결과다. "
     "값 분포가 크게 바뀌면(대량 이관·삭제 뒤) 다시 수집해야 한다. 히스토그램은 자동으로 갱신되지 않는다",
     DOWN + "; " + DBUP + "; " + sqlrun(T1_SQL) + "; " + CLEAN,
     [chk('앱 쿼리가 인덱스를 몇 만 번씩 찾아가지 않고 읽는다', grader(T1_G, '1')),
      chk('앱 쿼리의 결과가 그대로다', grader(T1_G, '2')),
      chk('티켓 40만 건과 상담원 2만 명, 인덱스가 그대로다', grader(T1_G, '3'))])

# ---------------------------------------------------------------- 2 통계는 있는데 계획이 그대로: optimizer_use_condition_selectivity
T2_SQL = ("DROP DATABASE IF EXISTS batch; CREATE DATABASE batch; USE batch; "
          "CREATE TABLE workers (id INT PRIMARY KEY, team CHAR(8) NOT NULL, name VARCHAR(30) NOT NULL) ENGINE=InnoDB; "
          "INSERT INTO workers SELECT seq, ELT(1 + seq % 4, 'blue', 'green', 'red', 'gold'), CONCAT('worker', seq) FROM seq_1_to_20000; "
          "CREATE TABLE runs (id INT AUTO_INCREMENT PRIMARY KEY, worker_id INT NOT NULL, outcome VARCHAR(10) NOT NULL, started_at DATETIME NOT NULL, log VARCHAR(100) NOT NULL, KEY k_worker (worker_id), KEY k_started (started_at)) ENGINE=InnoDB; "
          "INSERT INTO runs (worker_id, outcome, started_at, log) SELECT 1 + seq % 20000, IF(seq % 1000 = 7, 'failed', ELT(1 + seq % 3, 'ok', 'retry', 'skipped')), '2026-01-01' + INTERVAL seq MINUTE, REPEAT('x', 60) FROM seq_1_to_400000; "
          "ANALYZE TABLE workers, runs; ANALYZE TABLE runs PERSISTENT FOR COLUMNS (outcome) INDEXES ();")
T2_CFG = "# 옵티마이저가 계획을 세우는 시간을 줄이려고 2018 년 튜닝 가이드에서 가져온 설정\noptimizer_use_condition_selectivity=2\n# 동시 접속 한도\nmax_connections=150\n"
T2_G = r"""M="mariadb -N"
APP="SELECT w.team, COUNT(*) AS n, MAX(r.id) AS last_id FROM batch.runs r JOIN batch.workers w ON w.id = r.worker_id WHERE r.outcome = 'failed' AND r.started_at >= '2026-03-01' GROUP BY w.team"
e() { mariadbd --user=mysql --help --verbose 2>/dev/null | awk -v k="$1" '$1==k{print $2}'; }
case $1 in
1) timeout 12 $M -e "FLUSH STATUS; $APP; SHOW SESSION STATUS LIKE 'Handler_read_key'" > /tmp/.g_h 2>/dev/null
   k=$(tail -1 /tmp/.g_h | cut -f2); [ "${k:-999999}" -le 5000 ];;
2) v=$($M -e "SELECT @@global.optimizer_use_condition_selectivity" 2>/dev/null); [ "${v:-0}" -ge 3 ];;
3) v=$(e optimizer-use-condition-selectivity); [ "${v:-0}" -ge 3 ] && [ "$(e max-connections)" = 150 ];;
4) [ "$($M -e "SELECT CONCAT((SELECT COUNT(*) FROM batch.runs), ':', (SELECT COUNT(*) FROM batch.workers), ':', (SELECT COUNT(*) FROM batch.runs WHERE outcome='failed'), ':', (SELECT hist_size FROM mysql.column_stats WHERE db_name='batch' AND table_name='runs' AND column_name='outcome'))" 2>/dev/null)" = "400000:20000:400:254" ] \
   && [ "$($M -e "SELECT GROUP_CONCAT(DISTINCT index_name ORDER BY index_name) FROM information_schema.statistics WHERE table_schema='batch' AND table_name='runs'" 2>/dev/null)" = "k_started,k_worker,PRIMARY" ];;
esac
"""
b.nt('실패한 실행 집계가 여전히 느리다: 어제 통계를 다시 모았고 히스토그램도 있는데',
     '배치 시스템의 `batch.runs`(40만 건)에서 실패한 실행(`outcome = \'failed\'`, 전체의 0.1%)을 집계하는 쿼리가 느립니다. 앱 코드라서 고칠 수 없습니다. 어제 담당자가 `ANALYZE TABLE runs PERSISTENT FOR COLUMNS (outcome) INDEXES ()` 로 통계를 다시 모았고 `mysql.column_stats` 에 히스토그램도 들어 있는데 **계획이 그대로**입니다.\n\n'
     '`SELECT w.team, COUNT(*), MAX(r.id) FROM runs r JOIN workers w ON w.id = r.worker_id WHERE r.outcome = \'failed\' AND r.started_at >= \'2026-03-01\' GROUP BY w.team`\n\n'
     '원인을 찾아 고치세요. 통계를 또 모으거나 표·인덱스를 바꾸지 마세요(히스토그램은 그대로 있어야 합니다). **서버를 다시 시작하지 않고** 바로 적용하고, 재시작한 뒤에도 같아야 합니다. 설정 파일의 다른 설정은 그대로 둡니다.\n\n'
     '(채점은 새로 연결한 세션에서 앱 쿼리가 읽는 인덱스 항목 수를 봅니다.)',
     '통계가 있는데 쓰이지 않는다면, 서버가 조건의 선택도를 어디까지 반영할지 정하는 옵티마이저 변수를 찾아보세요. 지금 값과 설정 파일 양쪽을 함께 확인해야 합니다.',
     "mariadb -e \"SHOW GLOBAL VARIABLES LIKE 'optimizer_use_condition%'\"        # 2\n"
     "grep -rn optimizer_use_condition /etc/mysql/                              # 옛 튜닝 가이드에서 가져온 줄\n"
     "sed -i '/^optimizer_use_condition_selectivity/d' /etc/mysql/mariadb.conf.d/70-lab.cnf\n"
     "mariadb -e \"SET GLOBAL optimizer_use_condition_selectivity=DEFAULT\"\n"
     "mariadb -e \"SHOW GLOBAL VARIABLES LIKE 'optimizer_use_condition%'\"        # 4\n\n"
     "# optimizer_use_condition_selectivity 는 인덱스가 없는 열의 조건에 대해 서버가 통계(엔진 독립 통계와 히스토그램)를 얼마나 쓸지 정한다. 1 은 조건의 비율을 거의 반영하지 않고(filtered 100), 2 는 인덱스로 찾는 범위 조건(started_at)만 반영하며, 3 부터 인덱스 없는 열(outcome)의 조건을 열 통계(값 개수)로 계산하고(filtered 12), 4 가 기본값으로 히스토그램까지 쓴다(filtered 0.4). "
     "2 로 낮춰 두면 히스토그램이 있어도 서버는 outcome 조건을 무시하고 옛 계획을 고른다. 이 변수는 서버를 켠 채로 바꿀 수 있고 새로 연결하는 세션부터 적용된다(이미 열린 세션은 옛 값을 쓴다). "
     "SET GLOBAL 만 하면 재시작 때 설정 파일 값이 되돌아오므로 파일의 줄도 지워야 한다",
     DOWN + "; " + cfg(T2_CFG) + "; " + DBUP + "; " + sqlrun(T2_SQL) + "; " + CLEAN,
     [chk('새로 연결한 세션에서 앱 쿼리가 인덱스를 몇 만 번씩 찾아가지 않고 읽는다', grader(T2_G, '1')),
      chk('지금 서버의 설정 변수가 통계를 쓰는 값이다', grader(T2_G, '2')),
      chk('서버를 다시 시작해도 같은 값이고 다른 설정은 그대로다', grader(T2_G, '3')),
      chk('데이터와 인덱스, 히스토그램이 그대로다', grader(T2_G, '4'))])

# ---------------------------------------------------------------- 3 ANALYZE FORMAT=JSON 읽기: 예상과 실제가 어긋난 조건
T3_SQL = ("DROP DATABASE IF EXISTS ship; CREATE DATABASE ship; USE ship; "
          "CREATE TABLE customers (id INT PRIMARY KEY, tier CHAR(6) NOT NULL, region CHAR(6) NOT NULL) ENGINE=InnoDB; "
          "INSERT INTO customers SELECT seq, ELT(1 + CONV(SUBSTR(MD5(seq), 1, 3), 16, 10) % 4, 'gold', 'silver', 'bronze', 'basic'), ELT(1 + seq % 5, 'north', 'south', 'east', 'west', 'island') FROM seq_1_to_20000; "
          "CREATE TABLE products (id INT PRIMARY KEY, category VARCHAR(10) NOT NULL) ENGINE=InnoDB; "
          "INSERT INTO products SELECT seq, ELT(1 + CONV(SUBSTR(MD5(CONCAT('p', seq)), 1, 3), 16, 10) % 8, 'toy', 'book', 'food', 'tool', 'garden', 'pet', 'sport', 'music') FROM seq_1_to_2000; "
          "CREATE TABLE orders (id INT AUTO_INCREMENT PRIMARY KEY, customer_id INT NOT NULL, product_id INT NOT NULL, channel CHAR(6) NOT NULL, created_at DATETIME NOT NULL, KEY k_cust (customer_id), KEY k_prod (product_id)) ENGINE=InnoDB; "
          "INSERT INTO orders (customer_id, product_id, channel, created_at) SELECT 1 + CONV(SUBSTR(MD5(CONCAT('c', seq)), 1, 6), 16, 10) % 20000, 1 + CONV(SUBSTR(MD5(CONCAT('q', seq)), 1, 6), 16, 10) % 2000, ELT(1 + CONV(SUBSTR(MD5(CONCAT('h', seq)), 1, 3), 16, 10) % 2, 'web', 'app'), '2026-01-01' + INTERVAL seq MINUTE FROM seq_1_to_200000; "
          "CREATE TABLE shipments (id INT AUTO_INCREMENT PRIMARY KEY, order_id INT NOT NULL, state VARCHAR(10) NOT NULL, note VARCHAR(60) NOT NULL, KEY k_order (order_id)) ENGINE=InnoDB; "
          "INSERT INTO shipments (order_id, state, note) SELECT seq, IF(seq % 500 = 3, 'lost', 'delivered'), REPEAT('s', 50) FROM seq_1_to_200000; "
          "ANALYZE TABLE customers, products, orders, shipments;")
T3_G = r"""Q="SELECT c.region, COUNT(*) FROM ship.orders o JOIN ship.customers c ON c.id = o.customer_id JOIN ship.products p ON p.id = o.product_id JOIN ship.shipments s ON s.order_id = o.id WHERE c.tier = 'gold' AND p.category = 'toy' AND o.channel = 'web' AND s.state = 'lost' GROUP BY c.region"
# 학습자가 통계를 다시 모았어도 같은 기준으로 읽도록 이 세션에서는 엔진 독립 통계를 쓰지 않는다
timeout 14 mariadb -N --raw -e "SET SESSION use_stat_tables='NEVER'; ANALYZE FORMAT=JSON $Q" > /tmp/.g_j 2>/dev/null
[ -s /tmp/.g_j ] || exit 1
perl -e '
local $/; open F, "/tmp/.g_j"; my $j = <F>; close F;
my @t; for my $blk (split /"table_name": "/, $j) {
  next unless $blk =~ /^(\w+)"/; my $a = $1;
  next unless $blk =~ /"filtered": ([\d.]+)/; my $f = $1;
  next unless $blk =~ /"r_filtered": ([\d.]+)/; my $rf = $1;
  next unless $blk =~ /"attached_condition": "(?:\w+\.)?\Q$a\E\.`?(\w+)`? =/; my $c = $1;
  $rf = 0.001 if $rf < 0.001; push @t, [ "$a.$c", $f / $rf ];
}
print join("\n", map { $_->[0] } sort { $b->[1] <=> $a->[1] } @t), "\n";
' > /tmp/.g_exp
[ "$(wc -l < /tmp/.g_exp)" = 4 ] || exit 1
[ -s /tmp/off.txt ] || exit 1
tr -d '` \r' < /tmp/off.txt | sed -e '/^$/d' -e '$a\' > /tmp/.g_got
cmp -s /tmp/.g_exp /tmp/.g_got
"""
b.nt('택배 대조 쿼리가 느리다: 어느 조건의 예상이 가장 크게 빗나갔나',
     '`ship` 데이터베이스의 아래 쿼리가 느립니다(앱 코드라 고칠 수 없습니다). 일부러 **고치지 않고 읽기만** 하는 과제입니다.\n\n'
     '`SELECT c.region, COUNT(*) FROM orders o JOIN customers c ON c.id = o.customer_id JOIN products p ON p.id = o.product_id JOIN shipments s ON s.order_id = o.id WHERE c.tier = \'gold\' AND p.category = \'toy\' AND o.channel = \'web\' AND s.state = \'lost\' GROUP BY c.region`\n\n'
     '이 쿼리에는 네 표에 인덱스 없는 열의 조건이 하나씩 있습니다. 서버가 **예상한 통과 비율**과 **실제로 통과한 비율**의 차이가 큰 조건부터 순서대로, 표 별칭과 열 이름을 `/tmp/off.txt` 에 한 줄에 하나씩(`별칭.열` 형식, 네 줄) 적으세요. 예를 들어 `x.col` 처럼 씁니다.\n\n'
     '(오차의 크기는 예상 비율을 실제 비율로 나눈 값으로 비교합니다. 순서는 통계를 새로 모으기 전의 ANALYZE 출력을 기준으로 판정하므로, 통계를 다시 모으지 않고 읽기만 하세요.)',
     '쿼리 앞에 `ANALYZE FORMAT=JSON` 을 붙여 실행하면 표마다 예상 비율과 실제 비율이 나옵니다. 어느 항목이 예상이고 어느 것이 실제인지 이름을 보고 구분하세요. 출력이 길면 `grep` 으로 필요한 줄만 추리면 편합니다.',
     "mariadb ship -e \"ANALYZE FORMAT=JSON SELECT c.region, COUNT(*) FROM orders o JOIN customers c ON c.id = o.customer_id JOIN products p ON p.id = o.product_id JOIN shipments s ON s.order_id = o.id WHERE c.tier = 'gold' AND p.category = 'toy' AND o.channel = 'web' AND s.state = 'lost' GROUP BY c.region\" | sed 's/\\\\n/\\n/g' | grep -E 'table_name|\"filtered\"|r_filtered|attached_condition'\n"
     "cat > /tmp/off.txt <<'EOF'\ns.state\np.category\nc.tier\no.channel\nEOF\ncat /tmp/off.txt\n\n"
     "# filtered 는 서버가 예상한 통과 비율(%), r_filtered 는 실제로 통과한 비율이다. 통계가 없으면 서버는 모든 조건을 100% 통과한다고 본다. 실제 비율은 s.state = 'lost' 0.2%, p.category = 'toy' 12.5%, c.tier = 'gold' 약 25%, o.channel = 'web' 약 50% 라서 "
     "오차는 s.state(약 450배), p.category(약 8배), c.tier(약 4배), o.channel(약 2배) 순이다. 이 순서가 \"어느 열의 통계를 먼저 모을지\"의 우선순위가 된다. 고칠 때는 1번처럼 그 열만 PERSISTENT FOR COLUMNS 로 수집한다",
     DOWN + "; " + DBUP + "; " + sqlrun(T3_SQL) + "; " + CLEAN,
     [chk('/tmp/off.txt 에 네 줄이 있다', 'n=$(tr -d \'` \\r\' < /tmp/off.txt 2>/dev/null | grep -c .); [ "$n" = 4 ]'),
      chk('오차가 큰 조건부터 순서대로 적었다', grader(T3_G))])

# ---------------------------------------------------------------- 4 덮는 인덱스 + 겹치는 앞부분 인덱스 정리
T4_SQL = ("DROP DATABASE IF EXISTS billing; CREATE DATABASE billing; USE billing; "
          "CREATE TABLE orders (id INT AUTO_INCREMENT PRIMARY KEY, customer_id INT NOT NULL, status VARCHAR(10) NOT NULL, amount INT NOT NULL, note VARCHAR(200) NOT NULL, created_at DATETIME NOT NULL, KEY k_cust (customer_id), KEY k_created (created_at)) ENGINE=InnoDB; "
          "INSERT INTO orders (customer_id, status, amount, note, created_at) SELECT 1 + (seq * 7919) % 100, ELT(1 + (seq DIV 100) % 4, 'paid', 'cancel', 'wait', 'refund'), 1 + seq % 900, REPEAT('n', 180), '2026-01-01' + INTERVAL seq MINUTE FROM seq_1_to_300000; "
          "ANALYZE TABLE orders;")
T4_G = r"""M="mariadb -N"
Q="SELECT status, COUNT(*), SUM(amount) FROM billing.orders WHERE customer_id = 17 GROUP BY status"
# 방금 인덱스를 바꾼 직후에는 새 인덱스의 통계가 아직 없어 계획이 흔들릴 수 있으므로 통계를 먼저 갱신해 항상 같은 조건에서 잰다
timeout 10 $M -e "ANALYZE TABLE billing.orders" >/dev/null 2>&1
case $1 in
1) timeout 12 $M -e "EXPLAIN $Q" > /tmp/.g_e 2>/dev/null
   awk -F'\t' '{print $NF}' /tmp/.g_e | grep -qE '(^|; )Using index($|;)';;
2) # 이 쿼리 하나가 접근한 페이지 수(ANALYZE FORMAT=JSON 의 pages_accessed)는 서버의 다른 활동이 섞이지 않고 캐시 상태와도 무관하다
   pa=$(timeout 12 $M --raw -e "ANALYZE FORMAT=JSON $Q" 2>/dev/null | sed -n 's/.*"pages_accessed": *\([0-9]*\).*/\1/p' | head -1)
   [ -n "$pa" ] && [ "$pa" -lt 1000 ];;
3) IX="SELECT index_name, CONCAT(GROUP_CONCAT(column_name ORDER BY seq_in_index), ',') c FROM information_schema.statistics WHERE table_schema='billing' AND table_name='orders' GROUP BY index_name"
   [ "$($M -e "SELECT COUNT(*) FROM ($IX) a JOIN ($IX) b ON a.index_name <> b.index_name AND b.c LIKE CONCAT(a.c, '%')" 2>/dev/null)" = 0 ] \
   && [ "$($M -e "SELECT COUNT(*) FROM information_schema.statistics WHERE table_schema='billing' AND table_name='orders' AND index_name='k_created' AND column_name='created_at'" 2>/dev/null)" = 1 ];;
4) [ "$($M -e "SELECT CONCAT(COUNT(*), ':', SUM(amount), ':', COUNT(DISTINCT customer_id), ':', COUNT(DISTINCT status)) FROM billing.orders" 2>/dev/null)" = "300000:135060300:100:4" ];;
esac
"""
b.nt('고객별 주문 집계 화면이 느리다: 인덱스를 탔는데도 표를 9천 번 읽는다',
     '청구 시스템이 `billing.orders`(30만 건, 행이 넓습니다)에 보내는 화면용 쿼리입니다. 앱 코드라서 고칠 수 없습니다.\n\n'
     '`SELECT status, COUNT(*), SUM(amount) FROM orders WHERE customer_id = 17 GROUP BY status`\n\n'
     '`customer_id` 에 인덱스(`k_cust`)가 있고 EXPLAIN 에도 쓰인다고 나오는데 느립니다. 이 쿼리가 **표 본문까지 가지 않고 인덱스만 읽고** 끝나게 인덱스를 바꾸세요. '
     '주문을 저장하는 쪽도 인덱스 때문에 느려지고 있으므로, **앞부분이 같아 쓸모가 겹치는 인덱스는 남기지 마세요.** 다른 화면이 쓰는 `k_created` 는 그대로 둡니다. 데이터는 바꾸지 않습니다.\n\n'
     '(채점은 이 쿼리의 EXPLAIN 과 서버가 이 쿼리 하나로 접근한 페이지 수, 남은 인덱스의 구성을 봅니다.)',
     '`EXPLAIN` 의 `Extra` 에서 인덱스만으로 답하는지 알 수 있습니다. 쿼리가 쓰는 열을 모두 인덱스 안에 담으려면 어떤 열이 필요한지, 그 열들을 WHERE 와 GROUP BY 가 쓰는 순서로 놓으면 어떻게 되는지 생각해 보세요. 새 인덱스가 생기면 앞부분이 같은 기존 인덱스는 어떻게 되는지도 생각해 보세요.',
     "mariadb billing -e \"EXPLAIN SELECT status, COUNT(*), SUM(amount) FROM orders WHERE customer_id = 17 GROUP BY status\"        # key k_cust, Extra 에 Using index 가 없다\n"
     "mariadb billing -e \"ALTER TABLE orders ADD KEY k_cust_cover (customer_id, status, amount)\"\n"
     "mariadb billing -e \"ALTER TABLE orders DROP KEY k_cust\"\n"
     "mariadb billing -e \"SHOW INDEX FROM orders\"\n"
     "mariadb billing -e \"EXPLAIN SELECT status, COUNT(*), SUM(amount) FROM orders WHERE customer_id = 17 GROUP BY status\"        # Using index\n\n"
     "# k_cust 만 쓰면 인덱스에서 고객 17 의 3,000 행을 찾은 뒤 status 와 amount 를 읽으려고 행마다 표 본문(넓은 행)을 다시 찾아간다(접근한 페이지 약 9,000개). "
     "쿼리가 쓰는 열(customer_id, status, amount)을 모두 담은 인덱스(덮는 인덱스)는 인덱스만 훑고 끝나 6개로 줄고 EXPLAIN 의 Extra 에 Using index 가 나온다. status 까지만 넣으면(customer_id, status) amount 때문에 본문을 또 읽어 소용이 없고, 열 순서를 (customer_id, amount, status) 로 해도 인덱스만 읽지만 GROUP BY status 때문에 임시 표와 정렬이 더 생기고, (status, customer_id, amount) 는 customer_id 로 범위를 좁히지 못해 435개를 접근한다. 그래서 WHERE 열, GROUP BY 열, 집계하는 열 순서가 자연스럽다. "
     "새 인덱스 (customer_id, status, amount) 는 앞부분이 k_cust(customer_id) 와 같아 k_cust 가 쓸모없이 남아 쓰기만 느리게 하므로 지운다. 새 열을 표에 추가해서 푸는 방법(미리 합계를 저장하는 열 등)은 쓰기 코드까지 바꿔야 해서 이 과제의 '앱을 고칠 수 없다' 조건과 맞지 않는다",
     DOWN + "; " + DBUP + "; " + sqlrun(T4_SQL) + "; " + CLEAN,
     [chk('앱 쿼리가 인덱스만 읽고 끝난다', grader(T4_G, '1')),
      chk('앱 쿼리가 접근한 페이지 수가 적다', grader(T4_G, '2')),
      chk('앞부분이 같은 인덱스가 없고 k_created 는 그대로다', grader(T4_G, '3')),
      chk('주문 30만 건이 그대로다', grader(T4_G, '4'))])

# ---------------------------------------------------------------- 5 쓰기가 계속되는 표의 VARCHAR 를 멈춤 없이 가장 길게
MEM_SQL = ("DROP DATABASE IF EXISTS club; CREATE DATABASE club; USE club; "
           "CREATE TABLE members (id BIGINT AUTO_INCREMENT PRIMARY KEY, ts DATETIME(6) NOT NULL, src CHAR(1) NOT NULL, nick VARCHAR(40) CHARACTER SET utf8mb4 NOT NULL, bio VARCHAR(150) NOT NULL, KEY k_nick (nick)) ENGINE=InnoDB; "
           "INSERT INTO members (ts, src, nick, bio) SELECT SYSDATE(6) - INTERVAL seq SECOND, 's', CONCAT('member', seq), REPEAT('b', 120) FROM seq_1_to_400000; "
           "CREATE TABLE retention (id INT PRIMARY KEY) ENGINE=InnoDB; "
           + WPROC('club', 'members', 'ts, src, nick, bio', "SYSDATE(6), 'w', CONCAT('w', FLOOR(RAND()*100000)), 'bio'"))
T5_G = r"""M="mariadb -N"
alive() { n=$($M -e "SELECT COUNT(*) FROM club.members WHERE src='w' AND ts > SYSDATE(6) - INTERVAL 3 SECOND" 2>/dev/null); [ "${n:-0}" -ge 3 ]; }
case $1 in
1) # 한 글자가 최대 몇 바이트인지는 서버에서 읽어, 길이 칸이 한 바이트인 한계(255)까지의 글자 수를 계산한다
   want=$($M -e "SELECT FLOOR(255 / maxlen) FROM information_schema.character_sets WHERE character_set_name='utf8mb4'" 2>/dev/null)
   got=$($M -e "SELECT CONCAT(character_maximum_length, ',', character_set_name, ',', is_nullable) FROM information_schema.columns WHERE table_schema='club' AND table_name='members' AND column_name='nick'" 2>/dev/null)
   [ -n "$want" ] && [ "$got" = "$want,utf8mb4,NO" ];;
2) alive || exit 1
   g=$($M -e "SELECT IFNULL(MAX(g),99999999) FROM (SELECT TIMESTAMPDIFF(MICROSECOND, LAG(ts) OVER (ORDER BY id), ts) AS g FROM club.members WHERE src='w') x" 2>/dev/null)
   [ "${g:-99999999}" -lt 800000 ];;
3) # 표를 복사해 다시 만들면 표 번호가 새로 매겨진다: 설정 직후에 만든 retention 보다 번호가 작아야 처음 그 표 그대로다
   [ "$($M -e "SELECT (SELECT table_id FROM information_schema.innodb_sys_tables WHERE name='club/members') < (SELECT table_id FROM information_schema.innodb_sys_tables WHERE name='club/retention')" 2>/dev/null)" = 1 ];;
4) [ "$($M -e "SELECT COUNT(*) FROM club.members WHERE src='s'" 2>/dev/null)" = 400000 ] \
   && [ "$($M -e "SELECT COUNT(*) FROM information_schema.statistics WHERE table_schema='club' AND table_name='members' AND index_name='k_nick' AND column_name='nick'" 2>/dev/null)" = 1 ] \
   && ! ss -ltn 2>/dev/null | grep -E ':3306' | grep -vE '127\.0\.0\.1:3306|\[::1\]:3306';;
esac
"""
b.nt('닉네임을 늘려 달라는 요청: 가입은 계속 들어오고 배포 중에 멈추면 안 된다',
     '`club.members`(40만 건)에는 가입이 계속 저장되고 있습니다(저장 프로시저 `club.members_writer()` 를 도는 세션 하나입니다). 닉네임 열 `nick` 은 지금 `VARCHAR(40)` 이고, 기획팀이 **100자까지** 허용해 달라고 합니다. 이번 배포에서는 **가입 저장이 멈추는 변경은 허용되지 않고**, 100자는 다음 점검 창에서 하기로 했습니다.\n\n'
     '서비스를 멈추지 않고 지금 할 수 있는 **가장 긴 길이**로 `nick` 을 늘리세요. 열의 문자 집합과 `NOT NULL`, 인덱스(`k_nick`)와 기존 행은 그대로 둡니다. 서버를 다시 시작하지 않습니다. '
     '표를 복사해 다시 만드는 방식으로 바꾸면 가입 저장이 멈추므로 안 됩니다. 멈췄다면 과제를 **초기화**해서 처음부터 다시 하세요.\n\n'
     '(채점은 가입 저장이 한 번도 크게 멈추지 않았는지, 표를 다시 만들지 않았는지, 길이가 가장 긴지 봅니다.)',
     '`ALGORITHM` 을 지정하면 서버는 그 방식으로 할 수 없을 때 아무것도 바꾸지 않고 거절합니다. 거절 메시지가 경계를 알려 줍니다. 열이 한 글자에 몇 바이트를 쓰는지, 길이를 적는 칸이 몇 바이트인지가 단서입니다.',
     "mariadb club -e \"SHOW CREATE TABLE members\\G\" | grep nick\n"
     "mariadb club -e \"ALTER TABLE members MODIFY nick VARCHAR(100) CHARACTER SET utf8mb4 NOT NULL, ALGORITHM=INSTANT\"      # ERROR 1846 ... Cannot change column type. 아무것도 바뀌지 않는다\n"
     "mariadb club -e \"ALTER TABLE members MODIFY nick VARCHAR(64) CHARACTER SET utf8mb4 NOT NULL, ALGORITHM=INSTANT\"       # 거절\n"
     "mariadb club -e \"ALTER TABLE members MODIFY nick VARCHAR(63) CHARACTER SET utf8mb4 NOT NULL, ALGORITHM=INSTANT\"       # 성공\n"
     "mariadb club -e \"SHOW CREATE TABLE members\\G\" | grep nick\n\n"
     "# utf8mb4 는 한 글자에 최대 4바이트다. InnoDB 는 VARCHAR 의 실제 길이를 앞의 길이 칸에 적는데, 열의 최대 바이트 수가 255 이하이면 길이 칸이 1바이트이고 256 이상이면 2바이트다. "
     "63글자는 252바이트라서 칸의 크기가 그대로이므로 표를 건드리지 않고 정의만 바꾸는 INSTANT 로 끝난다. 64글자는 256바이트라 길이 칸이 2바이트로 커져 모든 행을 다시 써야 하므로 INSTANT·INPLACE 는 거절하고, "
     "ALGORITHM 을 적지 않으면 서버가 조용히 표를 복사해(COPY) 그동안 쓰기가 멈춘다. 그래서 운영에서는 ALGORITHM=INSTANT(또는 INPLACE, LOCK=NONE)를 적어 서버가 못 하면 실행하지 않고 거절하게 하는 편이 안전하다. "
     "100자는 복사가 필요하므로 점검 창에서 하거나 새 열을 추가해 값을 옮기는 계획을 따로 세워야 한다",
     DOWN + "; " + DBUP + "; " + sqlrun(MEM_SQL) + "; " + FLUSHWAIT + "; " + WRITER('club.members_writer') + "; " + CLEAN,
     [chk('nick 이 서비스를 멈추지 않는 선에서 가장 긴 길이다(문자 집합과 NOT NULL 은 그대로)', grader(T5_G, '1')),
      chk('가입을 저장하는 서비스가 계속 돌고 한 번도 크게 멈추지 않았다', grader(T5_G, '2')),
      chk('표를 다시 만들지 않았다', grader(T5_G, '3')),
      chk('기존 40만 행과 k_nick 이 그대로이고 서버는 이 컴퓨터에서만 접속을 받는다', grader(T5_G, '4'))])

# ---------------------------------------------------------------- 6 가입이 계속되는 표에 파생 열과 인덱스를 멈춤 없이: STORED 와 VIRTUAL, 한 문장으로 합치면 거절
ACC_SQL = ("DROP DATABASE IF EXISTS portal; CREATE DATABASE portal; USE portal; "
           "CREATE TABLE accounts (id BIGINT AUTO_INCREMENT PRIMARY KEY, ts DATETIME(6) NOT NULL, src CHAR(1) NOT NULL, email VARCHAR(80) NOT NULL, pad VARCHAR(320) NOT NULL) ENGINE=InnoDB; "
           "INSERT INTO accounts (ts, src, email, pad) SELECT SYSDATE(6) - INTERVAL seq SECOND, 's', CONCAT('u', seq, '@', IF(seq % 1000 = 7, 'rare.example.net', ELT(1 + seq % 5, 'a.example.com', 'b.example.com', 'c.example.org', 'd.example.net', 'e.example.io'))), REPEAT('p', 300) FROM seq_1_to_400000; "
           "CREATE TABLE retention (id INT PRIMARY KEY) ENGINE=InnoDB; "
           + WPROC('portal', 'accounts', 'ts, src, email, pad', "SYSDATE(6), 'w', CONCAT('w', FLOOR(RAND()*100000), '@w.example.com'), 'pad'"))
T6_G = r"""M="mariadb -N"
APP="SELECT COUNT(*) FROM portal.accounts WHERE email_domain = 'rare.example.net'"
alive() { n=$($M -e "SELECT COUNT(*) FROM portal.accounts WHERE src='w' AND ts > SYSDATE(6) - INTERVAL 3 SECOND" 2>/dev/null); [ "${n:-0}" -ge 3 ]; }
case $1 in
1) timeout 12 $M -e "SHOW SESSION STATUS LIKE 'Innodb_rows_read'; $APP; SHOW SESSION STATUS LIKE 'Innodb_rows_read'" > /tmp/.g_r 2>/dev/null
   b=$(sed -n 1p /tmp/.g_r | cut -f2); r=$(sed -n 2p /tmp/.g_r); a=$(tail -1 /tmp/.g_r | cut -f2)
   [ -n "$b" ] && [ -n "$a" ] && [ "$r" = 400 ] && [ $(( a - b )) -lt 20000 ];;
2) # 모든 행의 값이 이메일에서 계산한 값과 같고(가입이 계속되는 중에 들어온 행 포함) 비어 있는 행이 없다
   [ "$($M -e "SELECT COUNT(*) FROM portal.accounts WHERE NOT (email_domain <=> SUBSTRING_INDEX(email, '@', -1))" 2>/dev/null)" = 0 ] \
   && [ "$($M -e "SELECT COUNT(*) FROM portal.accounts WHERE src='s' AND email_domain = 'rare.example.net'" 2>/dev/null)" = 400 ];;
3) alive || exit 1
   g=$($M -e "SELECT IFNULL(MAX(g),99999999) FROM (SELECT TIMESTAMPDIFF(MICROSECOND, LAG(ts) OVER (ORDER BY id), ts) AS g FROM portal.accounts WHERE src='w') x" 2>/dev/null)
   [ "${g:-99999999}" -lt 250000 ];;
4) [ "$($M -e "SELECT (SELECT table_id FROM information_schema.innodb_sys_tables WHERE name='portal/accounts') < (SELECT table_id FROM information_schema.innodb_sys_tables WHERE name='portal/retention')" 2>/dev/null)" = 1 ] \
   && [ "$($M -e "SELECT COUNT(*) FROM portal.accounts WHERE src='s'" 2>/dev/null)" = 400000 ];;
esac
"""
b.nt('새 버전이 email_domain 열을 조회한다: 가입은 계속 들어오고 멈추면 안 된다',
     '`portal.accounts`(40만 건)에는 가입이 계속 저장되고 있습니다(저장 프로시저 `portal.accounts_writer()` 를 도는 세션 하나입니다). 내일 배포되는 새 앱 버전이 **`email_domain` 열**(이메일의 `@` 뒤 도메인)로 계정을 찾습니다.\n\n'
     '`SELECT COUNT(*) FROM accounts WHERE email_domain = \'rare.example.net\'`\n\n'
     '지금은 그 열이 없습니다. **가입 저장을 멈추지 않고** `email_domain` 열을 만들고 이 쿼리가 인덱스로 찾게 하세요. 값은 이메일에서 계산한 값이어야 하고, 앞으로 가입하는 행에도 앱 수정 없이 자동으로 맞아야 합니다. 서버는 다시 시작하지 않습니다. '
     '표를 복사해 다시 만드는 방식이 되면 가입 저장이 멈추므로 안 됩니다. 멈췄다면 과제를 **초기화**해서 다시 하세요.\n\n'
     '(채점은 가입 저장이 한 번도 크게 멈추지 않았는지, 표를 다시 만들지 않았는지, 모든 행의 값이 맞는지, 쿼리가 읽은 행 수를 봅니다.)',
     '`ALGORITHM` 을 지정해 두면 서버가 그 방식으로 할 수 없을 때 거절하고 이유를 알려 줍니다. 거절 메시지가 가리키는 이유를 따라 변경을 어떻게 나눌지 정하세요. 파생 열에는 값을 디스크에 저장하는 종류와 읽을 때 계산하는 종류가 있습니다.',
     "mariadb portal -e \"ALTER TABLE accounts ADD COLUMN email_domain VARCHAR(80) AS (SUBSTRING_INDEX(email, '@', -1)) STORED, ALGORITHM=INPLACE, LOCK=NONE\"    # ERROR 1845 ... Try ALGORITHM=COPY\n"
     "mariadb portal -e \"ALTER TABLE accounts ADD COLUMN email_domain VARCHAR(80) AS (SUBSTRING_INDEX(email, '@', -1)) VIRTUAL, ADD KEY k_domain (email_domain), ALGORITHM=INPLACE, LOCK=NONE\"    # ERROR 1846 ... cannot be combined with other ALTER TABLE actions\n"
     "mariadb portal -e \"ALTER TABLE accounts ADD COLUMN email_domain VARCHAR(80) AS (SUBSTRING_INDEX(email, '@', -1)) VIRTUAL, ALGORITHM=INSTANT\"\n"
     "mariadb portal -e \"ALTER TABLE accounts ADD KEY k_domain (email_domain), ALGORITHM=INPLACE, LOCK=NONE\"\n"
     "mariadb portal -e \"EXPLAIN SELECT COUNT(*) FROM accounts WHERE email_domain = 'rare.example.net'\"\n\n"
     "# STORED 열은 모든 행에 값을 써 넣어야 해서 표를 복사하는 방식(COPY)으로만 추가되고 그동안 쓰기가 멈춘다. VIRTUAL 열은 값을 저장하지 않고 읽을 때 계산하므로 INSTANT 로 정의만 더한다. "
     "그 열에 인덱스를 거는 것은 INPLACE 와 LOCK=NONE 으로 가능하지만 VIRTUAL 열을 더하는 변경은 다른 변경과 한 문장에 합칠 수 없어서 합치면 LOCK=NONE 이 거절된다. 이 표에서 ALGORITHM 과 LOCK 을 적지 않고 한 문장으로 합치면 서버는 거절하지 않고 쓰기를 막은 채로 인덱스를 만들어 저장이 환경에 따라 수백 ms 멈춘다. 그래서 열 추가와 인덱스 추가를 두 문장으로 나눈다. "
     "새로 가입하는 행은 생성 열이라 앱 수정 없이 자동으로 값이 맞는다. 일반 열을 INSTANT 로 더하고 UPDATE 로 채우는 방법은 UPDATE 를 한 번에 하면 30만 행을 갱신하는 동안 행 락을 오래 잡아 위험하고 새 행에는 값이 비어(트리거가 필요) 있다",
     DOWN + "; " + DBUP + "; " + sqlrun(ACC_SQL) + "; " + FLUSHWAIT + "; " + WRITER('portal.accounts_writer') + "; " + CLEAN,
     [chk('이 쿼리가 인덱스로 찾아 읽는 행이 적고 결과가 맞다', grader(T6_G, '1')),
      chk('모든 행의 email_domain 이 이메일에서 계산한 값이다', grader(T6_G, '2')),
      chk('가입을 저장하는 서비스가 계속 돌고 한 번도 크게 멈추지 않았다', grader(T6_G, '3')),
      chk('표를 다시 만들지 않았고 기존 40만 행이 그대로다', grader(T6_G, '4'))])

# ---------------------------------------------------------------- 객관식 / 빈칸 / 순서
b.choice('ANALYZE FORMAT=JSON 에서 filtered 100, r_filtered 0.2 가 나왔다면',
         '쿼리를 `ANALYZE FORMAT=JSON` 으로 돌렸더니 한 표의 항목이 `"filtered": 100`, `"r_filtered": 0.2` 였습니다. 이 숫자가 알려 주는 것으로 가장 알맞은 것은?',
         '앞의 숫자가 누가 한 것이고 뒤의 숫자가 누가 한 것인지 이름의 앞글자로 구분해 보세요.',
         ['서버는 거의 모두 통과한다고 봤지만 실제로는 0.2% 만 통과했다. 열 통계가 없다는 신호다',
          '조건을 통과한 행이 0.2% 뿐이라서 이 표에 걸린 인덱스는 쓸모가 없어 지워도 된다는 뜻이다',
          '이 표를 읽는 데 쓴 시간이 쿼리 전체의 0.2% 뿐이라서 이 표는 튜닝하지 않아도 된다는 뜻이다',
          '예상과 실제가 크게 달라서 서버가 실행 도중 계획을 바꿔 쿼리를 한 번 더 실행했다는 뜻이다'], 0,
         'ANALYZE FORMAT=JSON 에서 `filtered` 는 서버가 **예상한** 통과 비율(%)이고 `r_filtered` 의 `r_` 은 **실제로(real)** 측정했다는 뜻입니다. 인덱스 없는 열의 조건에 통계가 없으면 서버는 100% 로 가정하는데, 실제로는 0.2% 만 통과했으니 JOIN 순서를 잘못 고를 수 있습니다. '
         '해결은 그 열의 히스토그램을 수집하는 것입니다. 통과 비율은 인덱스의 필요 여부나 읽은 시간과는 다른 이야기이고, 서버는 실행 도중 계획을 바꾸지 않습니다(`r_loops`·`r_total_time_ms` 가 따로 있습니다).')
b.fill('히스토그램만 수집하는 ANALYZE 문', '`tickets` 의 `severity` 열 하나의 히스토그램만 수집하고 인덱스 통계는 건드리지 않는 문장을 완성하세요.', '일반 ANALYZE TABLE 은 히스토그램을 만들지 않습니다.',
       'ANALYZE TABLE tickets {0} FOR COLUMNS ({1}) INDEXES ();', ['PERSISTENT', 'severity', 'HISTOGRAM', 'agent_id', 'UPDATE'], [0, 1],
       '`PERSISTENT FOR COLUMNS (열) INDEXES ()` 는 지정한 열의 엔진 독립 통계(히스토그램 포함)만 `mysql.column_stats` 에 저장하고, `INDEXES ()` 로 인덱스 통계는 비워 둡니다. `HISTOGRAM` 이나 `UPDATE` 는 이 문법에 없습니다. '
       '`agent_id` 로 수집하면 문장은 성공하지만 느린 조건의 열이 아니라서 계획이 바뀌지 않습니다.')
b.order('계획이 갑자기 틀어졌을 때 점검 순서', '데이터가 쏠린 뒤 쿼리가 느려졌습니다. 서버의 실제 숫자를 근거로 고치는 순서대로 놓으세요. 어긋난 조건을 찾으려면 서버가 낸 실행 결과가 먼저 있어야 하고, 통계는 이미 있는지 확인해서 없을 때만 모으며, 고친 뒤에는 처음 읽었던 것과 같은 방법으로 확인합니다.', '모든 단계의 근거는 서버가 실제로 보여 주는 숫자입니다.',
        ['mysql.column_stats 에 그 열의 히스토그램이 있는지 확인한다', '그 열만 PERSISTENT FOR COLUMNS 로 통계를 수집한다', '예상(filtered)과 실제(r_filtered)가 크게 다른 표와 조건을 찾는다',
         '느려진 쿼리를 ANALYZE FORMAT=JSON 으로 실행해 출력을 얻는다', '같은 쿼리를 ANALYZE FORMAT=JSON 으로 다시 실행해 계획과 읽은 행이 바뀌었는지 비교한다'], [3, 2, 0, 1, 4],
        '쿼리를 실행해 출력을 얻고 → 예상과 실제가 어긋난 조건을 찾고 → 그 열의 통계가 이미 있는지 확인하고(있는데도 어긋나면 통계를 무시하는 설정을 의심) → 없으면 그 열만 수집하고 → 처음과 같은 방법으로 다시 재서 비교합니다. '
        '통계를 먼저 모으면 원인과 효과를 비교할 기준이 사라집니다.')

if __name__ == '__main__':
    preview(b)
