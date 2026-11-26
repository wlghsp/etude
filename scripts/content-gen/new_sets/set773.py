import sys, os, base64, zlib, datetime; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 773: MariaDB 표·인덱스 실습 2 (단원 46 "SQL 4 · 테이블과 인덱스" 의 두 번째 실습 짝). 방향(사용자 결정): SQL 을 쓰는 연습이 아니라,
# "인덱스가 있는데도 느리다" 를 진단하고 가장 작은 변경(인덱스 추가·열 문자 집합·서버 설정·인덱스 상태)으로 고치는 판단을 훈련한다.
# 비교한 세트(데이터베이스 분야 터미널·퀴즈 전체 + 단원 46 퀴즈 + 형제 세트 set641~768, 같은 도구 EXPLAIN/ANALYZE/SHOW INDEX/ALTER INDEX/optimizer_switch 를 DB 에서 질의):
#  - 505(EXPLAIN 읽기·함수/계산/문자열-숫자 비교(상수)·선두 컬럼·Using index·filesort·temporary 를 인덱스로), 506(슬로우 로그 켜기·dumpslow 요약·ANALYZE 로 실제 값 재기(고치기 전 기록)·
#    조건 둘이면 복합 인덱스(상태+기간)·OR 의 한쪽에 인덱스 없음·ANALYZE TABLE 낡은 통계), 513(EXPLAIN 한 번 읽기·인덱스 하나 만들기·슬로우 로그 켜기), 369(인덱스 기초)
#  - 747(자료형 바로잡기·FK·CHECK·겹치는 인덱스·쓰이지 않는 인덱스(IGNORED 로 시험 뒤 DROP)·접두 인덱스·생성 열·JOIN 열 자료형(INT 와 VARCHAR)·정렬 방향 객관식·key_len 빈칸·인덱스 정리 순서)
#  - 558(MDL)·561(온라인 DDL)·727(MyISAM→InnoDB 변환)·758(인덱스 없는 UPDATE 의 락)·768(서버 상태 읽기 4)·664~768 의 나머지 SELECT·백업·복제·락 실습
# 이 세트의 새 각도(모두 "인덱스가 있는데 왜?" 의 서로 다른 원인이고, 쿼리는 앱 코드라 고칠 수 없다):
#  1 JOIN 열의 문자 집합이 다르다(utf8mb3 와 utf8mb4): 열 정의가 둘 다 VARCHAR(40) 이라 같아 보이는데 인덱스가 안 쓰인다. 747:8 은 INT 와 VARCHAR 의 자료형 차이이고 원인을 보는 곳이 다르다
#    (SHOW CREATE TABLE 의 문자 집합). 이모지 행이 있어 좁은 쪽으로 줄이는 잘못된 고침을 막는다
#  2 ORDER BY ... LIMIT 에서 옵티마이저가 정렬 열의 인덱스를 거꾸로 걷는 계획을 고른다: EXPLAIN 의 rows 는 작은데 실제로는 거의 전부를 읽는다. ANALYZE 로 실제 읽은 행을 보고
#    (status, created_at) 복합 인덱스로 고친다. 506:3 의 ANALYZE 는 '고치기 전 값 기록'일 뿐이고 이 오판은 어느 세트에도 없다. 다른 화면의 created_at 인덱스는 지킨다
#  3 서버 설정(optimizer_switch 의 index_merge=off)이 오래된 튜닝 가이드에서 복사되어 OR 조건이 양쪽 인덱스를 못 쓴다: 표·인덱스는 멀쩡하고 설정 파일이 원인이다
#    (506:5 는 한쪽 인덱스가 없는 경우). 서버 재시작 후에도 유지되게 하고 다른 설정은 지킨다
#  4 이관 뒤 인덱스가 조용히 꺼져 있다: MyISAM 표의 DISABLE KEYS 상태(SHOW CREATE TABLE 에는 안 보이고 SHOW INDEX 의 Comment 에만 보인다)와 IGNORED 로 바뀐 인덱스
#    (747 은 IGNORED 를 '안 쓰는 인덱스를 시험하는 도구'로만 썼다). 727 은 MyISAM 을 InnoDB 로 바꾸는 일이다
#  5 복합 인덱스가 이미 있는데 가운데 열을 건너뛰는 조회: 선두 열만 맞고 뒤가 안 맞아 표 전체를 읽는다. 다른 화면이 같은 복합 인덱스를 쓰므로 그대로 두고 필요한 인덱스만 더한다
#    (505:6 은 선두 열이 없는 조회, 506:4 는 복합 인덱스가 아직 없는 경우)
# 객관식(선택도가 낮아 인덱스를 안 쓰는 것이 옳은 경우: FORCE INDEX 는 읽는 행을 줄이지 못한다), 빈칸(SHOW INDEX 의 Cardinality), 순서(MyISAM 대량 적재에서 인덱스를 끄고 켜는 순서)
# 채점: 학습자 SQL 은 실행하지 않고 EXPLAIN 과 실제 Handler 읽기 수(FLUSH STATUS 뒤 SHOW SESSION STATUS)·설정 파일·information_schema 로 결과 상태만 읽는다. 앱 쿼리는 채점기가 정한 문장을 그대로 돌린다.

def put(path, text):
    return f"echo {base64.b64encode(text.encode()).decode()} | base64 -d > {path}"
def sqlrun(sql):
    """긴 SQL 을 파일로 풀어 한 번에 실행하고 지운다 (셸 따옴표가 겹치지 않게)"""
    return put('/srv/.lab_setup.sql', sql) + "; mariadb --default-character-set=utf8mb4 < /srv/.lab_setup.sql; rm -f /srv/.lab_setup.sql"
def SETUP(sql, pre='', extra=''):
    return pre + DBUP + "; " + sqlrun("SET max_recursive_iterations=1000000; " + sql) + "; " + extra + CLEAN
def seq(n): return f"WITH RECURSIVE s(n) AS (SELECT 1 UNION ALL SELECT n+1 FROM s WHERE n<{n}) "
def val(expr_sql):
    return f'"$(mariadb -N -e "{expr_sql}" 2>/dev/null)"'
def eqv(label, sql, expected):
    return chk(label, f"[ {val(sql)} = '{expected}' ]")
def crc(s): return zlib.crc32(s.encode())

def explain_chk(label, db, query, alias, maxrows, want_type=None):
    """앱 쿼리를 EXPLAIN 해서 alias 줄의 type/key/rows 를 읽는다: key 가 있고 예상 행이 maxrows 이하"""
    typ = f'[ "$1" = {want_type} ] && ' if want_type else ''
    return chk(label,
        f"timeout 10 mariadb -N {db} -e \"EXPLAIN {query}\" > /tmp/.c_e.txt 2>/dev/null; "
        f"r=$(awk -F'\\t' '$3==\"{alias}\"{{print $4\" \"$6\" \"$9}}' /tmp/.c_e.txt | head -1); rm -f /tmp/.c_e.txt; set -- $r; "
        f"{typ}[ -n \"$2\" ] && [ \"$2\" != NULL ] && [ \"${{3:-999999}}\" -le {maxrows} ] 2>/dev/null")

def handler_sum(db, query):
    """쿼리를 실제로 한 번 실행하고 Handler_read_* 합계를 센다 (읽은 인덱스 항목·행 수). 같은 세션에서 FLUSH STATUS 직후 실행"""
    return (f"timeout 12 mariadb -N {db} -e \"FLUSH STATUS; {query}; SHOW SESSION STATUS LIKE 'Handler_read%'\" > /tmp/.c_h.txt 2>/dev/null")

b = SetBuilder(773, 'MariaDB 표·인덱스 실습 2: 인덱스가 있는데 느린 이유 진단하기',
               '인덱스가 있는데도 쿼리가 느릴 때는 "인덱스를 하나 더 만든다" 가 답이 아닌 경우가 많습니다. EXPLAIN 과 실제 읽은 행 수, SHOW INDEX, 서버 설정을 읽고 원인을 판단한 뒤 가장 작은 변경으로 고칩니다. '
               '문자 집합이 달라 JOIN 이 인덱스를 못 쓰는 경우, EXPLAIN 의 예상은 작은데 실제로는 거의 다 읽는 정렬 쿼리, 옛 튜닝 설정이 OR 조건의 인덱스 병합을 막는 경우, 이관 뒤 조용히 꺼진 인덱스, 복합 인덱스의 가운데 열을 건너뛰는 조회를 다룹니다. 앱 쿼리는 고칠 수 없다고 가정합니다.',
               'linux-db', '데이터베이스', 46, 90, '🔎',
               [{"title": "ANALYZE 문", "url": "https://mariadb.com/kb/en/analyze-statement/"}, {"title": "SHOW INDEX", "url": "https://mariadb.com/kb/en/show-index/"},
                {"title": "optimizer_switch", "url": "https://mariadb.com/kb/en/optimizer-switch/"}, {"title": "ALTER TABLE", "url": "https://mariadb.com/kb/en/alter-table/"},
                {"title": "무시되는 인덱스", "url": "https://mariadb.com/kb/en/ignored-indexes/"}, {"title": "문자 집합과 정렬 규칙", "url": "https://mariadb.com/kb/en/supported-character-sets-and-collations/"}], 773)

# ---------------------------------------------------------------- 1 JOIN 열 문자 집합
NICK_BEAR = '곰돌이🐻'
BEAR_HEX = NICK_BEAR.encode('utf-8').hex().upper()
T1 = [((n * 38) % 999 + 1, n % 90 + 10) for n in range(1, 30001)]      # (고객 번호, 내용 길이)
T1_C77 = [l for c, l in T1 if c == 77]
T1_EXPECT = f"{len(T1_C77)}:{sum(T1_C77)}"
T1_NICKCRC = sum(crc(f'user{c}') for c, _ in T1)
T1_SQL = ("DROP DATABASE IF EXISTS support; CREATE DATABASE support; USE support; "
          "CREATE TABLE customers (id INT PRIMARY KEY, nickname VARCHAR(40) CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci NOT NULL, UNIQUE KEY uq_nick (nickname)) ENGINE=InnoDB; "
          "CREATE TABLE tickets (id INT PRIMARY KEY, nickname VARCHAR(40) CHARACTER SET utf8mb3 COLLATE utf8mb3_general_ci NOT NULL, body_len INT NOT NULL, KEY k_nick (nickname)) ENGINE=InnoDB; "
          "INSERT INTO customers " + seq(999) + "SELECT n, CONCAT('user',n) FROM s; INSERT INTO customers VALUES (1000, '" + NICK_BEAR + "'); "
          "INSERT INTO tickets " + seq(30000) + "SELECT n, CONCAT('user',(n*38)%999+1), n%90+10 FROM s; ANALYZE TABLE customers, tickets;")
Q1 = "SELECT COUNT(*), SUM(t.body_len) FROM customers c JOIN tickets t ON t.nickname = c.nickname WHERE c.id = 77"
b.nt('고객 한 명의 티켓을 세는데 두 표의 닉네임이 같아 보여도 JOIN 이 티켓 3만 건을 다 훑는다',
     '고객 상세 화면이 느립니다. 앱이 `support` 데이터베이스에 보내는 쿼리는 아래 한 줄이고 **앱 코드라서 고칠 수 없습니다.**\n\n'
     '`SELECT COUNT(*), SUM(t.body_len) FROM customers c JOIN tickets t ON t.nickname = c.nickname WHERE c.id = 77`\n\n'
     '`tickets.nickname` 에는 인덱스(`k_nick`)가 있고 두 닉네임 열 모두 `VARCHAR(40)` 인데, EXPLAIN 을 보면 `tickets` 는 인덱스를 제대로 쓰지 못하고 3만 건 가까이 읽는다고 나옵니다. '
     '**표를 고쳐서** 이 쿼리가 `tickets` 를 인덱스로 찾게 하세요. 고객 닉네임(이모지 닉네임 포함)과 티켓 행, 쿼리 결과는 그대로여야 합니다.',
     '두 열의 정의에서 VARCHAR(40) 말고 눈여겨볼 것이 더 있습니다. 서버가 두 열을 비교할 때 어느 쪽 값을 바꿔서 맞추는지, 그러면 어느 표의 인덱스가 못 쓰이는지 생각해 보세요. 값이 줄지 않는 방향으로 고쳐야 합니다.',
     "mariadb support -e \"EXPLAIN SELECT COUNT(*), SUM(t.body_len) FROM customers c JOIN tickets t ON t.nickname = c.nickname WHERE c.id = 77\"   # tickets: type ALL, possible_keys NULL, 예상 3만 행\n"
     "mariadb support -e \"SHOW CREATE TABLE customers\\G\" | grep -i nickname\n"
     "mariadb support -e \"SHOW CREATE TABLE tickets\\G\" | grep -i nickname      # CHARACTER SET utf8mb3\n"
     "mariadb support -e \"ALTER TABLE tickets MODIFY nickname VARCHAR(40) CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci NOT NULL\"\n\n"
     "# customers.nickname 은 utf8mb4, tickets.nickname 은 utf8mb3(옛 utf8)이다. 서버는 비교 전에 좁은 쪽(utf8mb3) 값을 넓은 쪽(utf8mb4)으로 바꿔 맞추는데, 그러면 tickets 의 k_nick 은 변환된 값으로 찾을 수 없다.\n"
     "# 그래서 인덱스가 후보(possible_keys)에서도 빠지고 type 이 ALL(표 전체 훑기)로 나온다. 넓은 쪽 utf8mb4 로 맞추면 된다. 560 에서 본 utf8mb4 변환이 JOIN 인덱스에도 영향을 준다. 10.6 에는 optimizer_switch 의 cset_narrowing 이 있어 SET GLOBAL optimizer_switch='cset_narrowing=on' 만으로도 쿼리가 인덱스를 쓰게 할 수 있지만, 이는 임시 설정이라 서버를 재시작하면 사라지고 두 열의 문자 집합이 다른 원인은 그대로 남는다. 이 과제는 표를 고치는 것이므로 열의 문자 집합이 같아야 통과한다. 반대로 customers 를 utf8mb3 로 줄이면 이모지 닉네임이 들어가지 않아 오류가 나거나 글자가 깨진다.\n"
     "# 정렬 규칙(collation)은 customers 와 같은 utf8mb4_general_ci 로 맞춘다. 다른 규칙(예: utf8mb4_unicode_ci)으로 바꾸면 JOIN 이 'Illegal mix of collations' 오류를 낸다",
     SETUP(T1_SQL),
     [explain_chk('고객 77 의 티켓을 세는 앱 쿼리가 tickets 를 인덱스로 찾고 읽을 행이 100 이하로 예상된다', 'support', Q1, 't', 100, 'ref'),
      eqv('앱 쿼리 결과(티켓 수와 내용 길이 합계)가 그대로다', "SELECT CONCAT(COUNT(*),':',SUM(t.body_len)) FROM support.customers c JOIN support.tickets t ON t.nickname = c.nickname WHERE c.id = 77", T1_EXPECT),
      eqv('두 표의 닉네임 열이 같은 문자 집합이다', "SELECT COUNT(DISTINCT character_set_name) FROM information_schema.columns WHERE table_schema='support' AND column_name='nickname' AND table_name IN ('customers','tickets')", '1'),
      eqv('이모지 닉네임을 포함해 고객 1000명이 그대로다', "SELECT CONCAT(COUNT(*),':',(SELECT HEX(nickname) FROM support.customers WHERE id=1000)) FROM support.customers", f"1000:{BEAR_HEX}"),
      eqv('티켓 3만 건의 번호·닉네임이 그대로다', "SELECT CONCAT(COUNT(*),':',SUM(id),':',SUM(CRC32(nickname))) FROM support.tickets", f"30000:{sum(range(1, 30001))}:{T1_NICKCRC}")])

# ---------------------------------------------------------------- 2 ORDER BY ... LIMIT 오판
J_N = 120000
J_FAILED = 2000
Q2 = "SELECT id, created_at, payload FROM jobs WHERE status = 'failed' ORDER BY created_at DESC LIMIT 20"
Q2B = "SELECT COUNT(*) FROM jobs WHERE created_at >= '2026-03-20'"
T2_SQL = ("DROP DATABASE IF EXISTS batch; CREATE DATABASE batch; USE batch; "
          "CREATE TABLE jobs (id INT PRIMARY KEY, status VARCHAR(10) NOT NULL, created_at DATETIME NOT NULL, payload VARCHAR(40) NOT NULL, KEY k_status (status), KEY k_created (created_at)) ENGINE=InnoDB; "
          f"INSERT INTO jobs " + seq(J_N) + f"SELECT n, IF(n<={J_FAILED},'failed','done'), '2026-01-01' + INTERVAL n MINUTE, CONCAT('job-',n) FROM s; ANALYZE TABLE jobs;")
T2_RES = f"20 {sum(range(J_FAILED - 19, J_FAILED + 1))}"
import datetime
T2_CRC = (f"{J_N}:{sum(range(1, J_N + 1))}:{J_FAILED * crc('failed') + (J_N - J_FAILED) * crc('done')}:"
          f"{sum(crc((datetime.datetime(2026,1,1)+datetime.timedelta(minutes=n)).strftime('%Y-%m-%d %H:%M:%S')) for n in range(1, J_N + 1))}:{sum(crc(f'job-{n}') for n in range(1, J_N + 1))}")
b.nt('실패한 작업 20건을 보는 화면이 느리다: EXPLAIN 의 예상 행은 작은데',
     '작업 관리 화면의 "최근 실패 20건" 이 점점 느려집니다. `batch.jobs` 표(작업 12만 건, 실패 작업 2천 건)를 조회하는 쿼리는 아래와 같고 **앱 코드라서 고칠 수 없습니다.**\n\n'
     '`SELECT id, created_at, payload FROM jobs WHERE status = \'failed\' ORDER BY created_at DESC LIMIT 20`\n\n'
     'EXPLAIN 을 보면 `rows` 가 천 건 남짓이라 괜찮아 보이는데 실제로는 한참 걸립니다. **쿼리가 실제로 읽는 행이 300 건 이하**가 되게 고치세요. '
     '다른 화면의 "최근 며칠 건수"(`WHERE created_at >= \'2026-03-20\'`)는 지금처럼 `created_at` 인덱스를 써야 하니 그 인덱스는 건드리면 안 됩니다. 표의 행과 값은 그대로여야 합니다.',
     'EXPLAIN 의 rows 는 서버가 통계로 짐작한 값입니다. 쿼리를 실제로 실행해 읽은 행 수를 보여 주는 방법이 이 서버에 있는지 찾아 보세요. 서버가 어느 인덱스를 어느 방향으로 걷는지, 그 계획이 이 데이터 분포에서 왜 오판인지 생각해 보세요.',
     "mariadb batch -e \"EXPLAIN SELECT id, created_at, payload FROM jobs WHERE status = 'failed' ORDER BY created_at DESC LIMIT 20\"      # key k_created, type index, rows 약 1300\n"
     "mariadb batch -e \"ANALYZE SELECT id, created_at, payload FROM jobs WHERE status = 'failed' ORDER BY created_at DESC LIMIT 20\"      # r_rows 약 11만\n"
     "mariadb batch -e \"ALTER TABLE jobs ADD KEY k_status_created (status, created_at)\"\n\n"
     "# 서버는 실패 작업이 시간에 고르게 퍼져 있다고 보고, created_at 인덱스를 최신부터 거꾸로 걸으면 20건을 금방 채울 거라 계산해 그 계획을 고른다(예상 1300 행). 실제로는 실패 작업이 모두 가장 오래된 쪽에 몰려 있어서 거의 전부를 읽은 뒤에야 20건이 찬다.\n"
     "# ANALYZE 는 쿼리를 실제로 실행해 r_rows 로 실제 읽은 행 수를 보여 준다. (status, created_at) 복합 인덱스는 status 로 바로 찾고 그 안이 created_at 순서라 20건만 읽고 끝난다 (정렬도 필요 없다).\n"
     "# 새 인덱스가 생기면 k_status 는 앞부분이 같아 필요가 없어지지만 지우는 것은 선택이다. k_created 는 다른 화면이 쓰므로 지우거나 IGNORED 로 바꾸면 안 된다. ANALYZE TABLE 로 통계를 새로 만들어도 평균 분포는 그대로라 계획이 바뀌지 않는다",
     SETUP(T2_SQL),
     [chk('실패 작업 20건 쿼리가 읽는 인덱스 항목·행이 300 이하다',
          handler_sum('batch', Q2) + "; n=$(awk '$1 ~ /^Handler_read/ {s+=$2} END{print s+0}' /tmp/.c_h.txt); rm -f /tmp/.c_h.txt; [ \"$n\" -gt 0 ] && [ \"$n\" -le 300 ]"),
      chk('실패 작업 20건 쿼리의 결과(최신 실패 20건)가 그대로다',
          handler_sum('batch', Q2) + f"; r=$(awk -F'\\t' '$1 ~ /^[0-9]+$/ {{s+=$1;c++}} END{{print c\" \"s}}' /tmp/.c_h.txt); rm -f /tmp/.c_h.txt; [ \"$r\" = '{T2_RES}' ]"),
      explain_chk('"최근 며칠 건수" 쿼리가 여전히 인덱스를 써서 읽는다', 'batch', Q2B, 'jobs', 20000),
      eqv('작업 12만 건의 번호와 상태가 그대로다', "SELECT CONCAT(COUNT(*),':',SUM(id),':',SUM(CRC32(status)),':',SUM(CRC32(created_at)),':',SUM(CRC32(payload))) FROM batch.jobs", T2_CRC)])

# ---------------------------------------------------------------- 3 index_merge=off
M_N = 100000
M_ROWS = [(n, n % 5000, (n * 7) % 5000) for n in range(1, M_N + 1)]
Q3 = "SELECT id, body FROM msgs WHERE sender = 77 OR receiver = 88"
T3_HIT = [r for r in M_ROWS if r[1] == 77 or r[2] == 88]
T3_CFG = "[mysqld]\n# 2019 년 DB 튜닝 가이드에서 가져온 설정\nread_rnd_buffer_size=262144\noptimizer_switch=index_merge=off\n"
T3_SQL = ("DROP DATABASE IF EXISTS chat; CREATE DATABASE chat; USE chat; "
          "CREATE TABLE msgs (id INT PRIMARY KEY, sender INT NOT NULL, receiver INT NOT NULL, body VARCHAR(20) NOT NULL, KEY k_s (sender), KEY k_r (receiver)) ENGINE=InnoDB; "
          f"INSERT INTO msgs " + seq(M_N) + "SELECT n, n%5000, (n*7)%5000, CONCAT('m',n) FROM s; ANALYZE TABLE msgs;")
T3_PRE = put('/etc/mysql/mariadb.conf.d/70-tuning.cnf', T3_CFG) + "; "
# print-defaults 로 재시작 때 실제 적용될 optimizer_switch 를 순서대로 따라가 index_merge 와 index_merge_union 이 꺼져 있는지 본다
T3_EFFECTIVE = ("mariadbd --print-defaults 2>/dev/null | tr ' ' '\\n' | tr -d '\"' | sed -n 's/^--optimizer[_-]switch=//p' | "
                "awk -F, 'BEGIN{m=\"on\";u=\"on\"} {for(i=1;i<=NF;i++){split($i,kv,\"=\"); if($i==\"default\"){m=\"on\";u=\"on\"} if(kv[1]==\"index_merge\")m=kv[2]; if(kv[1]==\"index_merge_union\")u=kv[2]}} END{exit !(m!=\"off\" && u!=\"off\")}'")
b.nt('보낸 사람이나 받은 사람 조건인데 두 열 모두 인덱스가 있어도 메시지 10만 건을 통째로 읽는다',
     '메시지 조회가 느립니다. 앱이 `chat` 데이터베이스에 보내는 쿼리는 아래 한 줄이고 **앱 코드라서 고칠 수 없습니다.**\n\n'
     '`SELECT id, body FROM msgs WHERE sender = 77 OR receiver = 88`\n\n'
     '`sender` 와 `receiver` 에는 각각 인덱스가 있고 EXPLAIN 의 `possible_keys` 에도 둘 다 보이는데, 실제로는 `msgs` 를 처음부터 끝까지 읽습니다. 표와 인덱스는 바꾸지 말고 **서버 쪽을 고쳐서** 새 접속에서 이 쿼리가 인덱스를 쓰게 하세요. '
     '**서버를 다시 시작해도** 같아야 하고, 설정 파일에 있는 다른 설정은 그대로 두어야 합니다.',
     '표와 인덱스가 멀쩡한데 서버가 인덱스를 못 쓰게 된 이유를 서버 변수에서 찾아 보세요. 현재 값이 어디서 왔는지, 서버를 다시 띄울 때 읽는 설정 파일이 어디에 있는지도 확인해야 합니다. 지금 켜 둔 서버와 다음에 뜰 서버 둘 다 맞아야 합니다.',
     "mariadb chat -e \"EXPLAIN SELECT id, body FROM msgs WHERE sender = 77 OR receiver = 88\"          # type ALL, possible_keys k_s,k_r\n"
     "mariadb -e \"SELECT @@optimizer_switch\" | tr ',' '\\n' | grep index_merge                         # index_merge=off\n"
     "mariadbd --print-defaults | tr ' ' '\\n' | grep optimizer                                       # --optimizer_switch=index_merge=off\n"
     "grep -rn optimizer_switch /etc/mysql/\n"
     "sed -i '/^optimizer_switch/d' /etc/mysql/mariadb.conf.d/70-tuning.cnf\n"
     "mariadb -e \"SET GLOBAL optimizer_switch='index_merge=on'\"\n"
     "mariadb chat -e \"EXPLAIN SELECT id, body FROM msgs WHERE sender = 77 OR receiver = 88\"          # type index_merge, Using union(k_s,k_r)\n\n"
     "# index_merge 는 OR 의 양쪽 조건을 각자의 인덱스로 찾아 합치는 최적화인데, 옛 튜닝 가이드에서 복사한 설정이 이를 꺼 두었다. 그러면 인덱스가 둘 다 있어도 쓰지 못한다.\n"
     "# SET GLOBAL 은 이미 열린 접속에는 적용되지 않고 새 접속부터 적용되며 재시작하면 사라진다. 그래서 설정 파일의 줄도 함께 고쳐야 한다(줄을 지우거나 index_merge=on 으로 바꾼다). 같은 파일의 read_rnd_buffer_size 는 건드리지 않는다",
     SETUP(T3_SQL, pre=T3_PRE),
     [explain_chk('새 접속에서 OR 쿼리가 표 전체가 아니라 인덱스를 쓴다', 'chat', Q3, 'msgs', 2000),
      chk('서버를 다시 시작해도 OR 쿼리가 인덱스를 쓸 수 있는 설정이다 (설정 파일 기준)', T3_EFFECTIVE),
      chk('설정 파일의 다른 설정은 그대로 남아 있다', "mariadbd --print-defaults 2>/dev/null | tr ' ' '\\n' | grep -q '^--read_rnd_buffer_size=262144$'"),
      eqv('인덱스 두 개와 메시지 10만 건, 쿼리 결과가 그대로다',
          "SELECT CONCAT((SELECT COUNT(*) FROM information_schema.statistics WHERE table_schema='chat' AND table_name='msgs' AND index_name IN ('k_s','k_r')),':',COUNT(*),':',SUM(sender),':',SUM(receiver),':',(SELECT CONCAT(COUNT(*),'/',SUM(id)) FROM chat.msgs WHERE sender=77 OR receiver=88)) FROM chat.msgs",
          f"2:{M_N}:{sum(r[1] for r in M_ROWS)}:{sum(r[2] for r in M_ROWS)}:{len(T3_HIT)}/{sum(r[0] for r in T3_HIT)}")])

# ---------------------------------------------------------------- 4 조용히 꺼진 인덱스
L_N = 100000
P_N = 50000
Q4A = "SELECT COUNT(*) FROM access_log WHERE host = 'h77'"
Q4B = "SELECT id, name FROM products WHERE sku = 'SKU-000077'"
T4_SQL = ("DROP DATABASE IF EXISTS ops; CREATE DATABASE ops; USE ops; "
          "CREATE TABLE access_log (id INT PRIMARY KEY, host VARCHAR(20) NOT NULL, code INT NOT NULL, KEY k_host (host)) ENGINE=MyISAM; "
          "ALTER TABLE access_log DISABLE KEYS; "
          f"INSERT INTO access_log " + seq(L_N) + "SELECT n, CONCAT('h',n%2000), 200+n%5 FROM s; "
          "CREATE TABLE products (id INT PRIMARY KEY, sku VARCHAR(20) NOT NULL, name VARCHAR(30) NOT NULL, KEY k_sku (sku) IGNORED) ENGINE=InnoDB; "
          f"INSERT INTO products " + seq(P_N) + "SELECT n, CONCAT('SKU-',LPAD(n,6,'0')), CONCAT('item ',n) FROM s; ANALYZE TABLE products;")
T4_LOGSUM = sum(len(f'h{n % 2000}') for n in range(1, L_N + 1)) + sum(200 + n % 5 for n in range(1, L_N + 1))
T4_PSUM = sum(len(f'item {n}') for n in range(1, P_N + 1))
b.nt('이관을 마친 뒤 인덱스가 정의된 두 표가 모두 표 전체를 읽는다',
     '지난주 데이터 이관이 끝난 뒤 `ops` 데이터베이스의 두 조회가 갑자기 느려졌습니다. 두 쿼리는 **앱 코드라서 고칠 수 없습니다.**\n\n'
     '- `SELECT COUNT(*) FROM access_log WHERE host = \'h77\'`\n'
     '- `SELECT id, name FROM products WHERE sku = \'SKU-000077\'`\n\n'
     '`host` 와 `sku` 에는 인덱스가 정의되어 있는데(`SHOW CREATE TABLE` 에도 보입니다) EXPLAIN 은 두 표 모두 처음부터 끝까지 읽는다고 합니다. '
     '**표를 새로 설계하지 말고** 정의된 인덱스가 다시 쓰이게 고치세요. 두 표의 행은 그대로여야 합니다.',
     '`possible_keys` 가 비어 있다는 것은 서버가 그 인덱스를 후보로도 보지 않는다는 뜻입니다. 표 정의 말고 인덱스의 현재 상태를 자세히 보여 주는 문장이 있는지 찾아 보세요. 두 표의 원인은 서로 다릅니다.',
     "mariadb ops -e \"EXPLAIN SELECT COUNT(*) FROM access_log WHERE host = 'h77'\"        # type ALL, possible_keys NULL\n"
     "mariadb ops -e \"SHOW INDEX FROM access_log\\G\" | grep -i -E 'key_name|comment'           # k_host 의 Comment: disabled\n"
     "mariadb ops -e \"SHOW INDEX FROM products\\G\" | grep -i -E 'key_name|ignored'             # k_sku 의 Ignored: YES\n"
     "mariadb ops -e \"ALTER TABLE access_log ENABLE KEYS\"\n"
     "mariadb ops -e \"ALTER TABLE products ALTER INDEX k_sku NOT IGNORED\"\n\n"
     "# access_log 는 MyISAM 표이고 대량 적재 때 인덱스 갱신을 끄는 DISABLE KEYS 가 걸린 채 이관이 끝났다. 꺼진 인덱스는 서버가 쓰지 못하고, 이 상태는 SHOW CREATE TABLE 에는 안 보이며 SHOW INDEX 의 Comment 에 disabled 로 나온다. ENABLE KEYS 로 다시 만든다.\n"
     "# products 의 k_sku 는 IGNORED 로 바뀌어 있어서 서버가 후보로 보지 않는다. 인덱스를 지우지 않고 NOT IGNORED 로 되돌린다. (access_log 는 ENGINE=InnoDB 로 바꾸면 해결되지만 더 큰 변경이다. 인덱스를 지웠다 다시 만들면 정상 인덱스가 된다. 다만 기존 인덱스를 둔 채 하나 더 만들거나 REPAIR·OPTIMIZE·FORCE 로는 꺼진 상태가 풀리지 않는다)",
     SETUP(T4_SQL),
     [explain_chk('host 조회가 인덱스를 쓰고 읽을 행이 200 이하로 예상된다', 'ops', Q4A, 'access_log', 200),
      explain_chk('sku 조회가 인덱스를 쓰고 읽을 행이 200 이하로 예상된다', 'ops', Q4B, 'products', 200),
      eqv('로그 10만 건과 상품 5만 건이 그대로다',
          "SELECT CONCAT((SELECT COUNT(*) FROM ops.access_log),':',(SELECT SUM(CHAR_LENGTH(host)+code) FROM ops.access_log),':',(SELECT COUNT(*) FROM ops.products),':',(SELECT SUM(CHAR_LENGTH(name)) FROM ops.products))",
          f"{L_N}:{T4_LOGSUM}:{P_N}:{T4_PSUM}")])

# ---------------------------------------------------------------- 5 복합 인덱스의 가운데 열 건너뛰기
R_N = 200000
Q5A = "SELECT id, created_at, note FROM parcels WHERE region = 3 AND created_at >= '2026-01-01' + INTERVAL 197000 MINUTE"
Q5B = "SELECT COUNT(*) FROM parcels WHERE region = 3 AND status = 2"
T5_SQL = ("DROP DATABASE IF EXISTS ship; CREATE DATABASE ship; USE ship; "
          "CREATE TABLE parcels (id INT PRIMARY KEY, region TINYINT NOT NULL, status TINYINT NOT NULL, created_at DATETIME NOT NULL, note VARCHAR(20) NOT NULL, KEY k_rsc (region, status, created_at)) ENGINE=InnoDB; "
          f"INSERT INTO parcels " + seq(R_N) + "SELECT n, n%10+1, (n DIV 10)%5+1, '2026-01-01' + INTERVAL n MINUTE, CONCAT('p',n) FROM s; ANALYZE TABLE parcels;")
T5_A = [n for n in range(197000, R_N + 1) if n % 10 + 1 == 3]
T5_SUM = sum((n % 10 + 1) * 7 + (n // 10) % 5 + 1 for n in range(1, R_N + 1))
b.nt('복합 인덱스가 이미 있는데 지역별 최근 소포 조회가 표 전체를 읽는다',
     '배송 대시보드의 "내 지역 최근 소포" 조회가 느립니다. `ship.parcels` 표(소포 20만 건)에는 `(region, status, created_at)` 복합 인덱스 `k_rsc` 가 있는데도, 아래 쿼리는 **앱 코드라서 고칠 수 없고** EXPLAIN 은 표 전체를 읽는다고 합니다.\n\n'
     '`SELECT id, created_at, note FROM parcels WHERE region = 3 AND created_at >= \'2026-01-01\' + INTERVAL 197000 MINUTE`\n\n'
     '이 쿼리가 **읽는 인덱스 항목·행이 2000 이하**가 되게 고치세요. 다른 화면의 `WHERE region = 3 AND status = 2` 건수 조회는 지금처럼 `k_rsc` 로 빨라야 하고(읽는 행 8000 이하), 표의 행은 그대로여야 합니다.',
     'EXPLAIN 의 possible_keys 와 key 를 비교하고, 이 쿼리의 조건 열이 복합 인덱스의 어느 열들과 맞는지 순서대로 짚어 보세요. 인덱스는 앞에서부터 이어서만 쓸 수 있습니다. 다른 화면이 같은 인덱스를 쓴다는 점도 잊지 마세요.',
     "mariadb ship -e \"EXPLAIN SELECT id, created_at, note FROM parcels WHERE region = 3 AND created_at >= '2026-01-01' + INTERVAL 197000 MINUTE\"      # type ALL, possible_keys k_rsc, key NULL\n"
     "mariadb ship -e \"SHOW INDEX FROM parcels\"      # k_rsc = (region, status, created_at)\n"
     "mariadb ship -e \"ALTER TABLE parcels ADD KEY k_rc (region, created_at)\"\n\n"
     "# 이 쿼리는 region 과 created_at 만 쓰고 status 는 건너뛴다. k_rsc 는 region 다음이 status 라서 created_at 으로는 인덱스 범위를 좁힐 수 없다. 앞의 region(10가지 값, 전체의 10%)만으로는 인덱스를 쓰는 것보다 표를 읽는 편이 싸다고 서버가 판단해 표 전체를 읽는다.\n"
     "# (region, created_at) 인덱스는 region 으로 찾고 그 안에서 created_at 범위만 읽는다. k_rsc 는 region+status 조회가 쓰므로 지우거나 순서를 바꾸면 안 된다. (created_at, region) 처럼 region 까지 인덱스에 담는 순서도 통과한다. 반면 created_at 만 건 인덱스는 날짜 구간 전체(3000 행)를 읽고 region 을 거르므로 이 기준을 넘는다. ANALYZE TABLE 로 통계를 새로 만들어도 계획은 그대로다",
     SETUP(T5_SQL),
     [chk('지역·기간 조회가 읽는 인덱스 항목·행이 2000 이하다',
          handler_sum('ship', Q5A) + "; n=$(awk '$1 ~ /^Handler_read/ {s+=$2} END{print s+0}' /tmp/.c_h.txt); rm -f /tmp/.c_h.txt; [ \"$n\" -gt 0 ] && [ \"$n\" -le 2000 ]"),
      chk('지역·기간 조회의 결과(소포 수와 번호 합계)가 그대로다',
          handler_sum('ship', Q5A) + f"; r=$(awk -F'\\t' '$1 ~ /^[0-9]+$/ {{s+=$1;c++}} END{{print c\" \"s}}' /tmp/.c_h.txt); rm -f /tmp/.c_h.txt; [ \"$r\" = '{len(T5_A)} {sum(T5_A)}' ]"),
      chk('지역·상태 건수 조회가 읽는 인덱스 항목·행이 8000 이하다',
          handler_sum('ship', Q5B) + "; n=$(awk '$1 ~ /^Handler_read/ {s+=$2} END{print s+0}' /tmp/.c_h.txt); rm -f /tmp/.c_h.txt; [ \"$n\" -gt 0 ] && [ \"$n\" -le 8000 ]"),
      eqv('소포 20만 건이 그대로다', "SELECT CONCAT(COUNT(*),':',SUM(region*7+status),':',SUM(CRC32(created_at)),':',SUM(CRC32(note))) FROM ship.parcels", f"{R_N}:{T5_SUM}:{sum(crc((datetime.datetime(2026,1,1)+datetime.timedelta(minutes=n)).strftime('%Y-%m-%d %H:%M:%S')) for n in range(1, R_N + 1))}:{sum(crc(f'p{n}') for n in range(1, R_N + 1))}")])

# ---------------------------------------------------------------- 객관식·빈칸·순서
b.choice('인덱스가 있는데 EXPLAIN 이 표 전체를 읽는다고 할 때',
         '`tickets` 표 30만 건 중 `status = \'closed\'` 인 행이 297,000 건이고 `open` 은 3,000 건입니다. `status` 에 인덱스 `k_status` 가 있는데 `SELECT * FROM tickets WHERE status = \'closed\'` 를 EXPLAIN 하면 `type: ALL`, `possible_keys: k_status`, `key: NULL`, `rows` 약 30만 이고, `SHOW INDEX` 의 Cardinality 는 2 입니다. 방금 `ANALYZE TABLE tickets` 를 했는데도 같습니다. 동료가 "옵티마이저 버그니까 `FORCE INDEX (k_status)` 를 붙이자" 고 합니다. 맞는 판단은?',
         '조건에 맞는 행이 전체에서 차지하는 비율을 떠올려 보세요. 인덱스로 찾은 뒤에 행을 다시 읽으러 가는 비용도 생각해 보세요.',
         ['조건에 맞는 행이 거의 전부라 표를 읽는 쪽이 싸다. 인덱스를 강제해도 읽는 행이 줄지 않는다',
          '통계가 낡아서 그렇다. ANALYZE TABLE 을 한 번 더 하면 k_status 를 고르게 될 것이다',
          '인덱스가 깨져서 그렇다. k_status 를 지웠다가 다시 만들면 인덱스를 쓰게 될 것이다',
          '강제하면 읽는 행이 인덱스로 거의 없어져서 어떤 쿼리든 확실히 빨라지므로 붙이는 편이 안전하다'], 0,
         '`closed` 가 전체의 99% 라서 인덱스로 찾아도 거의 모든 행을 읽어야 하고, 인덱스 항목을 읽은 뒤 행을 다시 찾아가는 일까지 더해지므로 표를 처음부터 읽는 편이 쌉니다. 실제 MariaDB 10.6 에서 30만 건 표로 재 보면 표를 읽을 때는 행 30만 건 정도(Handler_read_rnd_next 300001), `FORCE INDEX` 로 인덱스를 강제해도 인덱스 항목 297,000 개(Handler_read_next 297000)를 읽어서 줄어들지 않았습니다. 통계를 새로 만든 직후에도 EXPLAIN 은 `type: ALL` 이었고(실제로 ANALYZE 뒤에 잰 결과), 인덱스가 깨진 것이 아니므로 다시 만들어도 같습니다. 같은 인덱스로 `status = \'open\'`(1%) 을 찾는 쿼리는 `ref` 로 인덱스를 씁니다. 인덱스를 쓰는지는 열에 인덱스가 있는지가 아니라 조건에 맞는 행의 비율(선택도)이 정합니다.')
b.fill('인덱스가 구별하는 값의 개수를 보는 열',
       '`SHOW INDEX FROM tickets` 의 결과에서 **인덱스가 구별하는 서로 다른 값의 추정 개수**를 보여 주는 열입니다. 이 값이 표의 행 수에 가까울수록 인덱스가 행을 잘 골라내고, 2 처럼 아주 작으면 조건에 맞는 행이 많아 인덱스가 잘 쓰이지 않습니다. 빈칸에 알맞은 열 이름을 고르세요.',
       '인덱스 한 줄에 붙는 통계 숫자 중 값이 얼마나 다양한지를 말해 주는 것을 찾아 보세요.',
       'SHOW INDEX FROM tickets;   -- 서로 다른 값의 개수(추정)는 {0} 열', ['Cardinality', 'Seq_in_index', 'Non_unique', 'Sub_part', 'Packed'], [0],
       '`Cardinality` 가 그 줄의 열까지 묶은 값이 서로 다른 개수의 추정치입니다. ANALYZE TABLE 로 갱신되고, 표의 행 수와 견주어 선택도를 짐작합니다. `Seq_in_index` 는 복합 인덱스에서 몇 번째 열인지, `Non_unique` 는 중복을 허용하는지(1 이면 허용), `Sub_part` 는 접두 인덱스의 길이, `Packed` 는 키 압축 여부입니다. (MariaDB 10.6 SHOW INDEX 의 열 이름을 그대로 확인한 것입니다)')
b.order('MyISAM 표에 이관 파일을 적재하는 순서',
        '이관 파일의 행을 MyISAM 표 `access_log` 에 넣습니다. 행을 넣을 때마다 보조 인덱스를 고치면 느리므로, 적재하는 동안만 보조 인덱스 갱신을 쉬게 했다가 적재가 끝나면 한꺼번에 만듭니다. 작업 전 상태 확인과 작업 후 결과 확인도 있습니다. 올바른 순서로 놓으세요.',
        '각 단계가 바로 앞 단계가 끝난 상태에서만 의미가 있는지 하나씩 따져 보세요.',
        ['ALTER TABLE ... ENABLE KEYS 로 보조 인덱스를 한꺼번에 다시 만든다',
         '이관 파일의 행을 INSERT 로 모두 적재한다',
         '작업이 끝난 뒤 SHOW INDEX 에 disabled 표시가 없고 EXPLAIN 이 인덱스를 쓰는지 확인한다',
         '작업을 시작하기 전에 SHOW INDEX 로 보조 인덱스가 정상 상태인지 본다',
         'ALTER TABLE ... DISABLE KEYS 로 보조 인덱스 갱신을 멈춘다'], [3, 4, 1, 0, 2],
        '작업 전 상태 확인 → DISABLE KEYS → 적재 → ENABLE KEYS → 작업 뒤 확인입니다. DISABLE KEYS 는 PRIMARY 와 UNIQUE 를 뺀 보조 인덱스 갱신을 멈추므로 적재 전에 해야 이득이 있고, ENABLE KEYS 는 그 인덱스를 적재된 행 전체로 한꺼번에 만듭니다. ENABLE KEYS 를 빼먹으면 SHOW INDEX 의 Comment 에 disabled 가 남아 서버가 그 인덱스를 쓰지 못합니다(이 세트의 4번 과제).')

if __name__ == '__main__':
    preview(b)
