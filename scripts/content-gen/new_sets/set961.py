import sys, os, base64, datetime; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 961: 큰 로그 표를 파티션으로 관리하기 (단원 46 "SQL 4 · 테이블과 인덱스"). 책 기반 보강 백로그 2번(docs/research/db_book_backlog_2026-12-03.md).
# 근거(개념만, 문장은 옮기지 않음): Effective MySQL Optimizing SQL Statements 3장 "MySQL Partitioning", High Performance MySQL 4판 7장(인덱스·표 관리).
# 비교한 세트: 513·561(대량 DELETE·배치 삭제·OPTIMIZE), 742·772(백업 로그 표), 802·815(큰 표 바꾸기). DB 검색: RANGE 파티션·REORGANIZE·EXPLAIN PARTITIONS 0건(DROP PARTITION 은 시스템 설계 786 빈칸 퀴즈에 개념으로만 나온다)
#   (PARTITION BY 는 윈도 함수에서만 나온다).
# 새 각도:
#  1 붙어 있는 표를 달별 RANGE COLUMNS 파티션으로 바꾸기: 기본 키에 파티션 열이 없으면 거절(1503)되므로 PK 를 (id, created_at) 로 함께 바꿔야 한다
#  2 보관 기간이 지난 달을 DELETE 대신 DROP PARTITION 으로 한 번에 지우기
#  3 다음 달 파티션을 만들어 두지 않아 새 달 첫날부터 INSERT 가 거절된다(1526): 다음 두 달 파티션 더하기
#  4 MAXVALUE 파티션에 새 달 행이 쌓였다: REORGANIZE PARTITION 으로 그 달을 떼어 내기
# 채점: information_schema.PARTITIONS·EXPLAIN PARTITIONS·행 수와 합계로 결과 상태만 읽는다. 3번은 채점기가 트랜잭션 안에서 넣어 보고 되돌린다.

def put(path, text):
    return f"echo {base64.b64encode(text.encode()).decode()} | base64 -d > {path}"
def sqlrun(sql):
    return put('/srv/.lab_setup.sql', sql) + "; mariadb --default-character-set=utf8mb4 < /srv/.lab_setup.sql; rm -f /srv/.lab_setup.sql"
def SETUP(sql):
    return DBUP + "; " + sqlrun("SET max_recursive_iterations=1000000; " + sql) + "; " + CLEAN
def seq(n): return f"WITH RECURSIVE s(n) AS (SELECT 1 UNION ALL SELECT n+1 FROM s WHERE n<{n}) "
def val(expr_sql):
    return f'"$(mariadb -N -e "{expr_sql}" 2>/dev/null)"'
def eqv(label, sql, expected):
    return chk(label, f"[ {val(sql)} = '{expected}' ]")

# 접속 로그: 2025-09-01 부터 160초마다 한 줄. n 이 끝 값이면 마지막 시각이 정해진다
START = datetime.datetime(2025, 9, 1)
def rows(n_max, step=160):
    return [START + datetime.timedelta(seconds=n * step) for n in range(1, n_max + 1)]
N = 80000          # 2025-09-01 ~ 2026-01-27
LOG_TBL = ("CREATE TABLE access_log (id BIGINT NOT NULL AUTO_INCREMENT, created_at DATETIME NOT NULL, path VARCHAR(60) NOT NULL, status SMALLINT NOT NULL, {pk}, KEY k_created (created_at)) ENGINE=InnoDB")
def fill(n, step=160):
    return (f"INSERT INTO access_log (created_at, path, status) " + seq(n) +
            f"SELECT '2025-09-01' + INTERVAL n*{step} SECOND, CONCAT('/api/items/', n%50), ELT(1+n%10,200,200,200,200,200,200,200,404,500,201) FROM s; ")
def months(*ms):  # ('202509','2025-10-01') ...
    return ', '.join(f"PARTITION p{m} VALUES LESS THAN ('{lt}')" for m, lt in ms)
M = [('202509', '2025-10-01'), ('202510', '2025-11-01'), ('202511', '2025-12-01'), ('202512', '2026-01-01'), ('202601', '2026-02-01'), ('202602', '2026-03-01')]
def summ(where=''):
    return f"SELECT CONCAT(COUNT(*),':',COALESCE(SUM(status),0),':',COALESCE(SUM(CRC32(path)),0)) FROM web.access_log {where}"
import zlib
STAT = [200, 200, 200, 200, 200, 200, 200, 404, 500, 201]
def expect(n, cond=lambda t: True, step=160):
    sel = [k for k in range(1, n + 1) if cond(START + datetime.timedelta(seconds=k * step))]
    return f"{len(sel)}:{sum(STAT[k % 10] for k in sel)}:{sum(zlib.crc32(f'/api/items/{k % 50}'.encode()) for k in sel)}"
def parts_of(q):  # EXPLAIN PARTITIONS 의 partitions 열
    return f"mariadb -N web -e \"EXPLAIN PARTITIONS {q}\" 2>/dev/null | head -1 | cut -f4"

b = SetBuilder(961, '큰 로그 표 파티션으로 관리하기: 달별 RANGE 파티션, 지난 달 통째로 지우기, 다음 달 준비, MAXVALUE 나누기',
               '날짜별로 쌓이고 오래된 것은 지우는 로그 표는 달마다 파티션을 나눠 두면 조회는 해당 달만 읽고, 지난 달은 DELETE 대신 파티션째 떼어 낼 수 있습니다. '
               '붙어 있는 표를 달별 파티션으로 바꾸면서 기본 키 제약을 만나 보고, 보관 기간이 지난 달을 한 번에 지우고, 다음 달 파티션이 없어 새 로그가 거절되는 사고와 MAXVALUE 파티션에 쌓인 새 달을 떼어 내는 일을 직접 합니다.',
               'linux-db', '데이터베이스', 46, 132, '🗂️',
               [{"title": "파티셔닝 개요", "url": "https://mariadb.com/kb/en/partitioning-overview/"},
                {"title": "ALTER TABLE", "url": "https://mariadb.com/kb/en/alter-table/"}], 961)
b.use_case = '날짜별로 쌓이는 로그·이력 표가 커져서 지난 데이터를 빨리 지우고 최근 데이터만 빨리 읽어야 할 때'

# ---------------------------------------------------------------- 1 붙어 있는 표를 달별 파티션으로
T1 = ("DROP DATABASE IF EXISTS web; CREATE DATABASE web; USE web; " + LOG_TBL.format(pk='PRIMARY KEY (id)') + "; " + fill(N) + "ANALYZE TABLE access_log;")
QNOV = "SELECT COUNT(*) FROM access_log WHERE created_at >= '2025-11-01' AND created_at < '2025-12-01'"
QJAN = "SELECT COUNT(*) FROM access_log WHERE created_at >= '2026-01-01' AND created_at < '2026-02-01'"
QSEP = "SELECT COUNT(*) FROM access_log WHERE created_at >= '2025-09-10' AND created_at < '2025-09-20'"
MONTH_RANGES = [('2025-09-01', '2025-10-01'), ('2025-10-01', '2025-11-01'), ('2025-11-01', '2025-12-01'), ('2025-12-01', '2026-01-01'), ('2026-01-01', '2026-02-01')]
SOL1 = ("ALTER TABLE access_log DROP PRIMARY KEY, ADD PRIMARY KEY (id, created_at) PARTITION BY RANGE COLUMNS (created_at) (" + months(*M[:5]) + ", PARTITION pmax VALUES LESS THAN (MAXVALUE))")
b.nt('접속 로그 표를 달별 파티션으로 나누려는데 서버가 거절한다',
     '`web.access_log` 에는 2025년 9월부터 2026년 1월까지 접속 로그 8만 건이 들어 있고 앞으로 계속 쌓입니다. 조회는 늘 "어느 달" 단위이고, 보관 기간이 지난 달은 통째로 지울 예정입니다.\n\n'
     '이 표를 `created_at` 의 **달마다 파티션 하나**가 되도록 `RANGE` 파티션으로 바꾸세요. 2025년 9월~2026년 1월은 달마다 따로 나뉘어야 하고, 그 뒤에 들어올 로그도 거절되지 않아야 합니다.\n\n'
     '- 로그 8만 건은 그대로여야 합니다.\n- `id` 는 지금처럼 자동 증가로 채워지고, `created_at` 인덱스도 그대로 둡니다.\n\n'
     '처음 시도하면 오류가 날 수 있습니다. 오류 메시지가 무엇을 요구하는지 읽고 해결하세요.',
     '`ALTER TABLE ... PARTITION BY RANGE COLUMNS (created_at) (PARTITION ... VALUES LESS THAN (...), ...)` 형식입니다. 오류가 나면 기본 키에 무엇이 빠졌는지 보세요. 기본 키를 바꾸는 변경과 파티션 정의는 한 문장에 함께 적을 수 있습니다. 나중 로그를 받으려면 끝이 없는 파티션이 필요합니다.',
     "mariadb web -e \"" + SOL1 + "\"\n"
     "mariadb web -e \"EXPLAIN PARTITIONS " + QNOV + "\"   # partitions: p202511 하나\n\n"
     "# 파티션 열(created_at)이 기본 키에 없으면 ERROR 1503 'A PRIMARY KEY must include all columns in the table's partitioning function' 이 난다.\n"
     "# 파티션마다 따로 B-트리를 갖기 때문에, 서버는 유일함을 파티션 하나 안에서만 확인할 수 있다. 그래서 PK·UNIQUE 는 파티션 열을 포함해야 한다.\n"
     "# PK 를 (id, created_at) 로 바꾸면 id 의 유일함은 자동 증가가 지켜 준다. MAXVALUE 파티션(pmax)은 아직 나누지 않은 나중 로그를 받는다",
     SETUP(T1),
     [chk('created_at 으로 RANGE 파티션이 되어 있다',
          "[ " + val("SELECT COUNT(*) FROM information_schema.PARTITIONS WHERE table_schema='web' AND table_name='access_log' AND partition_method LIKE 'RANGE%' AND partition_expression LIKE '%created_at%'") + " -ge 5 ]"),
      chk('9월~1월의 한 달 조회가 각각 파티션 하나만 읽고, 다섯 달이 모두 다른 파티션이다',
          "seen=''; for m in " + ' '.join(f"'{a}|{b}'" for a, b in MONTH_RANGES) + "; do lo=${m%|*}; hi=${m#*|}; "
          "p=$(mariadb -N web -e \"EXPLAIN PARTITIONS SELECT COUNT(*) FROM access_log WHERE created_at >= '$lo' AND created_at < '$hi'\" 2>/dev/null | head -1 | cut -f4); "
          "[ -n \"$p\" ] && [ \"$p\" != NULL ] && [ \"${p#*,}\" = \"$p\" ] || exit 1; case \" $seen \" in *\" $p \"*) exit 1;; esac; seen=\"$seen $p\"; done"),
      chk('나중 날짜의 로그도 받는다 (넣어 보고 되돌림)',
          "mariadb web -e \"START TRANSACTION; INSERT INTO access_log (created_at, path, status) VALUES ('2026-07-15 10:00:00','/check',200); ROLLBACK;\" >/dev/null 2>&1"),
      chk('id 는 자동 증가이고 created_at 인덱스가 남아 있다',
          "[ " + val("SELECT COUNT(*) FROM information_schema.COLUMNS WHERE table_schema='web' AND table_name='access_log' AND column_name='id' AND extra LIKE '%auto_increment%'") + " = 1 ] && "
          "[ " + val("SELECT COUNT(*) FROM information_schema.STATISTICS WHERE table_schema='web' AND table_name='access_log' AND column_name='created_at' AND seq_in_index=1 AND index_name<>'PRIMARY'") + " -ge 1 ]"),
      eqv('로그 8만 건이 그대로다', summ(), expect(N))])

# ---------------------------------------------------------------- 2 지난 달 통째로 지우기
T2 = ("DROP DATABASE IF EXISTS web; CREATE DATABASE web; USE web; " + LOG_TBL.format(pk='PRIMARY KEY (id, created_at)') +
      " PARTITION BY RANGE COLUMNS (created_at) (" + months(*M) + ", PARTITION pmax VALUES LESS THAN (MAXVALUE)); " + fill(N) + "ANALYZE TABLE access_log;")
CUT = datetime.datetime(2025, 12, 1)
b.nt('보관 기간이 지난 로그를 DELETE 하지 않고 한 번에 지우기',
     '`web.access_log` 는 이미 달마다 파티션으로 나뉘어 있습니다. 로그는 **지난 달과 이번 달만** 보관합니다. 지금은 2026년 1월이라 12월·1월 로그만 남기고, **2025년 12월 1일 이전 로그**는 모두 지워야 합니다.\n\n'
     '`DELETE` 로 수만 건을 지우면 오래 걸리고 언두 로그와 복제 지연이 커지며, 지워도 파일이 줄지 않습니다. **지울 달의 파티션을 통째로 떼어 내세요.** 2025년 12월 이후 로그와 앞으로 쓸 파티션은 그대로여야 합니다.',
     '`SELECT partition_name, partition_description, table_rows FROM information_schema.PARTITIONS WHERE table_schema=\'web\'` 로 어느 파티션이 어느 달인지 먼저 보세요. `ALTER TABLE` 에 파티션을 떼어 내는 절이 있고, 이름을 쉼표로 여러 개 적을 수 있습니다.',
     "mariadb -e \"SELECT partition_name, partition_description, table_rows FROM information_schema.PARTITIONS WHERE table_schema='web' AND table_name='access_log'\"\n"
     "mariadb web -e \"ALTER TABLE access_log DROP PARTITION p202509, p202510, p202511\"\n\n"
     "# DROP PARTITION 은 그 파티션의 파일을 통째로 지우는 일이라 건수와 상관없이 금방 끝나고 디스크도 바로 돌아온다. 행마다 언두를 남기는 DELETE 와 다르다.\n"
     "# 파티션 이름의 달과 실제 범위(partition_description 은 '이 값 미만')를 꼭 대조한다. p202511 은 '2025-12-01' 미만이라 11월까지다.\n"
     "# 파티션은 남기고 행만 비우는 TRUNCATE PARTITION 도 있지만, 지난 달 파티션은 다시 쓸 일이 없으니 떼어 낸다",
     SETUP(T2),
     [chk('12월 1일 이전 로그가 남아 있지 않다', "[ " + val("SELECT COUNT(*) FROM web.access_log WHERE created_at < '2025-12-01'") + " = 0 ]"),
      chk('지난 달 파티션이 남아 있지 않다',
          "[ " + val("SELECT COUNT(*) FROM information_schema.PARTITIONS WHERE table_schema='web' AND table_name='access_log' AND partition_description IN ('''2025-10-01''','''2025-11-01''','''2025-12-01''')") + " = 0 ]"),
      chk('12월부터의 파티션과 MAXVALUE 파티션이 그대로다',
          "[ " + val("SELECT GROUP_CONCAT(partition_description ORDER BY partition_ordinal_position) FROM information_schema.PARTITIONS WHERE table_schema='web' AND table_name='access_log'") + " = \"'2026-01-01','2026-02-01','2026-03-01',MAXVALUE\" ]"),
      eqv('12월 이후 로그가 그대로다', summ(), expect(N, lambda t: t >= CUT))])

# ---------------------------------------------------------------- 3 다음 달 파티션이 없다
N3 = 97000    # 2025-09-01 ~ 2026-02-28
T3 = ("DROP DATABASE IF EXISTS web; CREATE DATABASE web; USE web; " + LOG_TBL.format(pk='PRIMARY KEY (id, created_at)') +
      " PARTITION BY RANGE COLUMNS (created_at) (" + months(*M) + "); " + fill(N3) + "ANALYZE TABLE access_log;")
QMAR = "SELECT COUNT(*) FROM access_log WHERE created_at >= '2026-03-01' AND created_at < '2026-04-01'"
QAPR = "SELECT COUNT(*) FROM access_log WHERE created_at >= '2026-04-01' AND created_at < '2026-05-01'"
b.nt('3월 1일 0시부터 로그가 하나도 저장되지 않는다',
     '3월 1일 0시가 되자 앱 로그에 `ERROR 1526 (HY000): Table has no partition for value from column_list` 가 쏟아지고 `web.access_log` 에 새 로그가 저장되지 않습니다. 달마다 다음 달 파티션을 손으로 만들어 왔는데 이번에는 잊었습니다.\n\n'
     '**3월과 4월 로그가 각각 자기 달 파티션에 저장되도록** 파티션을 더하세요(다음 달까지 미리 만들어 두기). 기존 로그와 파티션은 그대로여야 합니다.',
     '마지막 파티션이 어디까지 받는지(`partition_description`) 보세요. 끝이 정해진 RANGE 파티션 뒤에는 `ALTER TABLE ... ADD PARTITION (...)` 으로 이어 붙일 수 있습니다.',
     "mariadb -e \"SELECT partition_name, partition_description FROM information_schema.PARTITIONS WHERE table_schema='web' AND table_name='access_log'\"   # 마지막이 '2026-03-01' 미만\n"
     "mariadb web -e \"ALTER TABLE access_log ADD PARTITION (PARTITION p202603 VALUES LESS THAN ('2026-04-01'), PARTITION p202604 VALUES LESS THAN ('2026-05-01'))\"\n"
     "mariadb web -e \"EXPLAIN PARTITIONS " + QMAR + "\"   # p202603\n\n"
     "# RANGE 파티션은 어느 파티션에도 들지 않는 값을 거절한다. 그래서 다음 달 파티션은 그 달이 오기 전에 만들어 둬야 하고, 보통 예약 작업(이벤트·cron)으로 몇 달 앞서 만든다.\n"
     "# MAXVALUE 파티션을 두면 거절은 없지만 새 달 로그가 모두 그 파티션에 섞여 쌓인다(4번 과제). ADD PARTITION 은 빈 파티션만 만들어 금방 끝난다",
     SETUP(T3),
     [chk('3월·4월 로그를 받는다 (넣어 보고 되돌림)',
          "mariadb web -e \"START TRANSACTION; INSERT INTO access_log (created_at, path, status) VALUES ('2026-03-01 00:00:05','/check',200), ('2026-04-30 23:59:00','/check',200); ROLLBACK;\" >/dev/null 2>&1"),
      chk('3월 조회와 4월 조회가 서로 다른 파티션 하나씩만 읽는다',
          f"a=$({parts_of(QMAR)}); b=$({parts_of(QAPR)}); "
          "for p in \"$a\" \"$b\"; do [ -n \"$p\" ] && [ \"$p\" != NULL ] && [ \"${p#*,}\" = \"$p\" ] || exit 1; done; [ \"$a\" != \"$b\" ]"),
      chk('기존 여섯 달 파티션이 그대로다',
          "[ " + val("SELECT GROUP_CONCAT(partition_description ORDER BY partition_ordinal_position) FROM information_schema.PARTITIONS WHERE table_schema='web' AND table_name='access_log' AND partition_ordinal_position<=6") + " = \"'2025-10-01','2025-11-01','2025-12-01','2026-01-01','2026-02-01','2026-03-01'\" ]"),
      eqv('기존 로그가 그대로다', summ(), expect(N3))])

# ---------------------------------------------------------------- 4 MAXVALUE 파티션에 쌓인 새 달
N4 = 103000   # 2025-09-01 ~ 2026-03-10
T4 = ("DROP DATABASE IF EXISTS web; CREATE DATABASE web; USE web; " + LOG_TBL.format(pk='PRIMARY KEY (id, created_at)') +
      " PARTITION BY RANGE COLUMNS (created_at) (" + months(*M) + ", PARTITION pmax VALUES LESS THAN (MAXVALUE)); " + fill(N4) + "ANALYZE TABLE access_log;")
b.nt('파티션을 안 만들었는데 3월 로그가 거절되지 않았다: MAXVALUE 파티션에서 3월 떼어 내기',
     '이 서버의 `web.access_log` 는 마지막에 `MAXVALUE` 파티션(`pmax`)이 있어서 3월 파티션을 잊었어도 로그가 거절되지 않았습니다. 대신 3월 1일부터 지금(3월 11일)까지의 로그가 모두 `pmax` 에 쌓여 있어, 3월 로그를 나중에 따로 떼어 지울 수 없습니다.\n\n'
     '`pmax` 에서 **3월 로그를 3월 파티션으로 떼어 내세요.** 그 뒤에도 4월 이후 로그를 받을 `MAXVALUE` 파티션은 남아 있어야 하고, 로그는 한 건도 사라지면 안 됩니다.',
     '파티션 하나를 여러 개로 다시 나누는 절이 있습니다(`ALTER TABLE ... REORGANIZE PARTITION 원래이름 INTO (...)`). 새로 만드는 파티션들의 범위를 합치면 원래 파티션의 범위와 같아야 합니다.',
     "mariadb -e \"SELECT partition_name, partition_description, table_rows FROM information_schema.PARTITIONS WHERE table_schema='web' AND table_name='access_log'\"\n"
     "mariadb web -e \"ALTER TABLE access_log REORGANIZE PARTITION pmax INTO (PARTITION p202603 VALUES LESS THAN ('2026-04-01'), PARTITION pmax VALUES LESS THAN (MAXVALUE))\"\n"
     "mariadb web -e \"EXPLAIN PARTITIONS " + QMAR + "\"   # p202603\n\n"
     "# ADD PARTITION 은 MAXVALUE 파티션 뒤에 붙일 수 없다(그 뒤의 값이 없으므로). 그래서 pmax 를 'p202603 + 새 pmax' 로 다시 나눈다.\n"
     "# REORGANIZE 는 원래 파티션의 행을 새 파티션들로 옮겨 쓰므로 pmax 에 쌓인 행이 많을수록 오래 걸린다. 다음 달 파티션을 미리 만들어 pmax 를 늘 비워 두면 REORGANIZE 가 순간에 끝난다",
     SETUP(T4),
     [chk('3월 조회가 MAXVALUE 가 아닌 파티션 하나만 읽는다',
          f"a=$({parts_of(QMAR)}); [ -n \"$a\" ] && [ \"$a\" != NULL ] && [ \"${{a#*,}}\" = \"$a\" ] && "
          "[ \"$(mariadb -N -e \"SELECT partition_description FROM information_schema.PARTITIONS WHERE table_schema='web' AND table_name='access_log' AND partition_name='$a'\" 2>/dev/null)\" != MAXVALUE ]"),
      chk('마지막 파티션은 여전히 MAXVALUE 이고, 그 안에 3월 로그가 없다',
          "[ " + val("SELECT partition_description FROM information_schema.PARTITIONS WHERE table_schema='web' AND table_name='access_log' ORDER BY partition_ordinal_position DESC LIMIT 1") + " = MAXVALUE ] && "
          "p=" + val("SELECT partition_name FROM information_schema.PARTITIONS WHERE table_schema='web' AND table_name='access_log' ORDER BY partition_ordinal_position DESC LIMIT 1") + "; "
          "[ \"$(mariadb -N web -e \"SELECT COUNT(*) FROM access_log PARTITION ($p)\" 2>/dev/null)\" = 0 ]"),
      chk('3월 파티션에 4월 이후 로그가 들어가지 않는다 (4월 조회가 3월 파티션을 읽지 않는다)',
          f"m=$({parts_of(QMAR)}); a=$({parts_of(QAPR)}); [ -n \"$m\" ] && [ -n \"$a\" ] && case \",$a,\" in *\",$m,\"*) exit 1;; esac"),
      eqv('로그 10만 3천 건이 그대로다', summ(), expect(N4))])

# ---------------------------------------------------------------- 객관식·빈칸·순서
b.choice('파티션을 나눴는데도 모든 파티션을 읽는 조회',
         '1번처럼 달별로 나눈 `access_log` 에서 아래 네 조회를 `EXPLAIN PARTITIONS` 로 봤습니다. **파티션 하나만 읽는** 조회는?',
         '서버가 조건만 보고 "이 값은 어느 파티션에만 있다" 를 알 수 있어야 나머지 파티션을 건너뜁니다. 파티션 열에 함수를 씌우면 어떻게 될까요?',
         ["WHERE created_at >= '2025-11-15' AND created_at < '2025-11-16'",
          "WHERE DATE(created_at) BETWEEN '2025-11-15' AND '2025-11-15'",
          "WHERE path = '/api/items/3' AND status = 500 AND id > 1000",
          "WHERE id BETWEEN 12000 AND 12999 AND path LIKE '/api/%'"], 0,
         "파티션 열 `created_at` 을 그대로 범위로 비교하면 서버가 11월 파티션만 남기고 나머지를 건너뜁니다(파티션 가지치기). `DATE(created_at)` 처럼 열에 함수를 씌우면 어느 파티션인지 계산할 수 없어 여섯 파티션을 모두 읽습니다(MariaDB 10.6 에서 실제로 확인). `path` 나 `id` 처럼 파티션 열이 없는 조건도 모든 파티션을 뒤져야 하고, 파티션마다 인덱스를 따로 찾으므로 오히려 느려질 수 있습니다. 파티션은 조회 조건에 파티션 열이 늘 들어가는 표에서만 이득입니다.")
b.choice('파티션한 표에 UNIQUE 를 걸 때',
         '달별로 나눈 `access_log` 에 "요청 번호 `request_id` 는 중복되면 안 된다" 는 요구가 생겨 `ALTER TABLE access_log ADD UNIQUE KEY uq_req (request_id)` 를 실행했더니 오류가 납니다. 가장 맞는 설명은?',
         '1번 과제에서 기본 키가 거절당한 이유와 같습니다.',
         ['유일함은 파티션 하나 안에서만 확인되므로 UNIQUE 는 파티션 열(created_at)을 포함해야 한다',
          'request_id 에 이미 중복 값이 들어 있어서다. 중복된 행을 지우면 그대로 만들어진다',
          '파티션한 표에는 PRIMARY KEY 말고는 어떤 인덱스도 새로 만들 수 없기 때문이다',
          'UNIQUE 인덱스는 MAXVALUE 파티션이 있는 표에 만들 수 없으므로 pmax 를 지우면 된다'], 0,
         '파티션마다 인덱스가 따로 있어서, 서버는 새 행이 들어갈 파티션 하나 안에서만 중복을 확인할 수 있습니다. 그래서 PRIMARY KEY 와 UNIQUE 는 파티션 열을 모두 포함해야 하고, 그렇지 않으면 ERROR 1503 이 납니다. `(request_id, created_at)` 으로 만들면 만들어지지만 "같은 요청 번호가 다른 날 다시 오는 것" 은 막지 못합니다. 일반 보조 인덱스는 얼마든지 만들 수 있고(1번의 created_at 인덱스), MAXVALUE 파티션과는 관계없습니다.')
b.fill('조회가 읽는 파티션 보기',
       '어느 파티션을 읽는지 보여 주는 명령입니다. 빈칸을 채우세요.',
       '1번 과제의 풀이 확인에 쓴 명령입니다. 결과에 `partitions` 열이 생깁니다.',
       "{0} SELECT COUNT(*) FROM access_log WHERE created_at >= '2025-11-01' AND created_at < '2025-12-01';",
       ['EXPLAIN PARTITIONS', 'SHOW PARTITIONS', 'ANALYZE PARTITION', 'CHECK PARTITION', 'EXPLAIN EXTENDED'], [0],
       '`EXPLAIN PARTITIONS` 는 보통 EXPLAIN 결과에 `partitions` 열을 더해, 조건으로 걸러지고 남은 파티션 이름을 보여 줍니다(위 조회는 `p202511` 하나). `SHOW PARTITIONS` 라는 문은 없고 파티션 목록은 `information_schema.PARTITIONS` 에서 봅니다. `ANALYZE PARTITION`·`CHECK PARTITION` 은 `ALTER TABLE` 의 파티션 관리 절로 통계를 다시 만들거나 점검하는 일이고, `EXPLAIN EXTENDED` 는 filtered 열과 다시 쓴 쿼리를 보여 줍니다.')
b.order('달마다 하는 파티션 관리 순서',
        '달별 파티션 로그 표를 매달 1일 새벽 예약 작업으로 관리합니다. 지난 달과 이번 달만 보관하고, MAXVALUE 파티션은 늘 비워 둡니다. 한 번의 작업에서 할 일을 순서대로 놓으세요.',
        '새 로그를 받을 자리와 지울 대상 중 무엇이 먼저 준비돼야 사고가 덜 날지, 지우기 전에 무엇을 확인해야 할지 생각해 보세요.',
        ['방금 확인한 보관 기간 밖의 파티션을 DROP PARTITION 으로 떼어 낸다',
         '새 파티션까지 들어간 목록을 information_schema.PARTITIONS 로 보고, 지울 파티션의 범위(partition_description)가 보관 기간 밖인지 확인한다',
         '작업의 첫 단계로, 비어 있는 pmax 를 REORGANIZE 로 나눠 다음다음 달 파티션을 미리 만든다',
         '작업 결과를 다시 조회해 파티션 목록과 범위가 예상과 같은지 기록한다'], [2, 1, 0, 3],
        '새 달 로그를 받을 파티션을 먼저 만들어 두면 지우기 단계가 실패해도 서비스에는 영향이 없습니다(비어 있는 pmax 를 나누는 것이라 금방 끝납니다). 지우기 전에는 이름이 아니라 실제 범위를 확인해야 엉뚱한 달을 지우지 않습니다. 떼어 낸 파티션은 되돌릴 수 없으므로 필요하면 그 전에 백업을 받고, 마지막에 결과를 기록해 다음 달 작업과 대조합니다.')

if __name__ == '__main__':
    preview(b)
