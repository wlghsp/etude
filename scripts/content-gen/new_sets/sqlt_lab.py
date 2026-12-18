# SQL 튜닝 분야(세트 1600~1649) 실습 공통 도구. docs/specs/spec_sql_tuning_category.md "실습 채점 방식".
# - 데이터: setup 이 SEQUENCE 엔진(seq_1_to_N)과 결정적인 식으로 만든다(무작위 없음). 표마다 STATS_SAMPLE_PAGES 를 크게 두고 마지막에 ANALYZE.
# - 채점: 실행 시간이 아니라 EXPLAIN(실행하지 않음)·Handler_read 카운터·결과 대조로 한다. 학습자 쿼리 파일은 SELECT 한 문장만 받는다(예외는 명세 4 의 (가)·(나)).
# - 기준 결과는 setup 이 /var/lib/etude-tune(700)에 둔다. 학습자가 바꿀 수 있는 표에서 기대값을 다시 계산하지 않는다.
import base64
from gen_pilot_sets import DBUP, CLEAN, chk

REF = '/var/lib/etude-tune'  # 기준 결과 폴더
ROWS = f'{REF}/rows'  # setup 이 끝날 때 shop 의 표마다 행 수를 적어 둔다. 읽은 양을 재는 검사는 이 값과 같을 때만 통과한다


def put(path, text):
    return f"echo {base64.b64encode(text.encode()).decode()} | base64 -d > {path}"


def sqlrun(sql, db=''):
    return put('/srv/.lab_setup.sql', sql) + f"; mariadb --default-character-set=utf8mb4 {db} < /srv/.lab_setup.sql; rm -f /srv/.lab_setup.sql"


# 주문 50만 건 + 고객 5만 명. 값은 seq 로만 정해져 실행마다 같다.
#  orders.cust_id: 0~49999 고르게(고객마다 10건), status: A(60%) B(25%) C(10%) D(4%) E(1%) — 한 고객의 주문 10건도 상태가 섞인다
#  (seq % 100 만 쓰면 cust_id=(seq*7)%50000 과 맞물려 한 고객의 주문이 모두 같은 상태가 된다. FLOOR(seq/50000) 로 섞는다), amount: 0~9972, created_at: 2026-01-01 ~ 2026-12-20 (12월 주문은 20일까지)
#  customers.grade: G/S/B, region: r0~r16, phone: '010' + 8자리 문자열
SHOP = ("DROP DATABASE IF EXISTS shop; CREATE DATABASE shop; USE shop; "
        "CREATE TABLE customers (id INT PRIMARY KEY, name VARCHAR(20) NOT NULL, grade CHAR(1) NOT NULL, region VARCHAR(10) NOT NULL, phone VARCHAR(20) NOT NULL) ENGINE=InnoDB STATS_SAMPLE_PAGES=200; "
        "INSERT INTO customers SELECT seq, CONCAT('c', seq), ELT(1 + seq % 3, 'G', 'S', 'B'), CONCAT('r', seq % 17), CONCAT('010', LPAD((seq * 7919) % 100000000, 8, '0')) FROM seq_0_to_49999; "
        "CREATE TABLE orders (id INT PRIMARY KEY AUTO_INCREMENT, cust_id INT NOT NULL, status CHAR(1) NOT NULL, amount INT NOT NULL, created_at DATETIME NOT NULL, memo VARCHAR(40) NOT NULL) ENGINE=InnoDB STATS_SAMPLE_PAGES=200; "
        "INSERT INTO orders (cust_id, status, amount, created_at, memo) SELECT (seq * 7) % 50000, "
        "CASE WHEN st < 60 THEN 'A' WHEN st < 85 THEN 'B' WHEN st < 95 THEN 'C' WHEN st < 99 THEN 'D' ELSE 'E' END, "
        "(seq * 13) % 9973, '2026-01-01' + INTERVAL ((seq * 61) % 31536000) SECOND, CONCAT('m', seq) FROM (SELECT seq, (seq + FLOOR(seq / 50000) * 37) % 100 AS st FROM seq_1_to_500000) s; ")


def SETUP(sql, ref=''):
    """서버를 띄우고 SQL 을 실행한 뒤 통계를 모은다. ref 는 기준 결과를 만드는 셸 명령(REF 폴더에 쓴다)."""
    tail = f"; {ref}" if ref else ''
    return ("umask 022; " + DBUP + "; " + sqlrun(sql) + f"; rm -rf {REF}; mkdir -p {REF}; chmod 700 {REF}{tail}; " + ROW_COUNTS + f" > {ROWS}; " + CLEAN
            + "; mkdir -p /root/tune")


# shop 의 표마다 "표이름 행수" 한 줄씩. 표 이름은 식별자 그대로라 따옴표를 붙이지 않는다
ROW_COUNTS = ("for t in $(mariadb -N -e \"SELECT table_name FROM information_schema.tables WHERE table_schema='shop' AND table_type='BASE TABLE' ORDER BY 1\"); "
              "do echo \"$t $(mariadb -N shop -e \"SELECT COUNT(*) FROM $t\" 2>/dev/null)\"; done")


def data_same():
    """setup 때 있던 표의 행 수가 그대로인지. 행을 지워 읽는 양을 줄이는 길을 막는다(결과 md5 만으로는 맞는 행만 남기고 지운 것을 못 잡는다)."""
    return (f"[ -s {ROWS} ] && for t in $(cut -d' ' -f1 {ROWS}); do echo \"$t $(mariadb -N shop -e \"SELECT COUNT(*) FROM $t\" 2>/dev/null)\"; done "
            f"| cmp -s - {ROWS}")


def no_new_tables():
    """setup 때 없던 표가 생기지 않았는지. 결과를 미리 계산해 둔 새 표를 읽어 읽는 양을 줄이는 길을 막는다(data_same 은 있던 표만 센다).
    setup 직후 사용자 데이터베이스는 shop 하나뿐이라, 시스템 데이터베이스를 뺀 모든 표의 수를 REF/rows 줄 수와 비교한다(다른 데이터베이스에 만든 표도 잡는다)."""
    return (f"[ -s {ROWS} ] && [ \"$(mariadb -N -e \"SELECT COUNT(*) FROM information_schema.tables WHERE table_schema NOT IN "
            "('mysql','information_schema','performance_schema','sys') AND table_type='BASE TABLE'\")\" "
            f"= \"$(wc -l < {ROWS})\" ]")


def ANALYZED(*tables):
    return f"ANALYZE TABLE {', '.join(tables)};"


def save_ref(name, query, db='shop'):
    """기준 쿼리의 결과 요약(행 수 + md5)을 REF/name 에 둔다."""
    return (f"mariadb -N --default-character-set=utf8mb4 {db} -e {shq(query)} | md5sum > {REF}/{name}")


def shq(s):
    return "'" + s.replace("'", "'\\''") + "'"


def one_select(path):
    """파일이 SELECT(또는 WITH) 한 문장인지. 끝 세미콜론 하나는 허락한다. 주석 줄은 뺀다."""
    return (f"[ -s {path} ] && body=\"$(grep -v '^[[:space:]]*--' {path} | tr '\\n' ' ' | sed 's/[[:space:]]*;[[:space:]]*$//')\" && "
            "case \"$body\" in *';'*) exit 1;; esac && "
            "printf '%s' \"$body\" | grep -qiE '^[[:space:]]*(select|with)[[:space:]]'")


def body_of(path):
    return f"$(grep -v '^[[:space:]]*--' {path} | tr '\\n' ' ' | sed 's/[[:space:]]*;[[:space:]]*$//')"


def same_result(path, name, db='shop', secs=5):
    """학습자 쿼리 결과가 기준 결과와 같은지. 읽기 전용 트랜잭션 + 시간 한도 안에서 실행한다."""
    return (one_select(path) + " && "
            f"printf 'START TRANSACTION READ ONLY; SET STATEMENT max_statement_time={secs} FOR %s; ROLLBACK;' \"{body_of(path)}\" "
            f"| mariadb -N --default-character-set=utf8mb4 {db} 2>/dev/null | md5sum | cmp -s - {REF}/{name}")


def same_swapped(path, name, swaps, secs=5):
    """쿼리 속 글자(좌표·전화번호·날짜)를 다른 값으로 바꿔 실행한 결과가 그 값의 기준 결과(REF/name)와 같은지. 결과를 숫자로 적어 넣는 길을 막는다.
    문제 본문에 그 글자를 쿼리에 그대로 두라고 밝힌다. swaps 는 (원래 글자, 바꿀 글자) 목록이다."""
    sed = ' '.join(f"-e 's/{a.replace('.', '[.]')}/{b}/g'" for a, b in swaps)
    has = ' && '.join(f"printf '%s' \"{body_of(path)}\" | grep -qF '{a}'" for a, _ in swaps)
    return (one_select(path) + " && " + has + " && "
            f"printf 'START TRANSACTION READ ONLY; SET STATEMENT max_statement_time={secs} FOR %s; ROLLBACK;' \"$(printf '%s' \"{body_of(path)}\" | sed {sed})\" "
            f"| mariadb -N --default-character-set=utf8mb4 shop 2>/dev/null | md5sum | cmp -s - {REF}/{name}")


def explain_rows(path, db='shop'):
    """학습자 쿼리의 표 형식 EXPLAIN (실행하지 않음). 열: id select_type table type possible_keys key key_len ref rows filtered Extra"""
    return f"printf 'EXPLAIN %s' \"{body_of(path)}\" | mariadb -N --default-character-set=utf8mb4 {db} 2>/dev/null"


def plan_has(path, awk_cond, db='shop'):
    """EXPLAIN 행 가운데 awk 조건(-F'\\t', $3 table, $4 type, $6 key, $9 rows, $10 Extra)을 만족하는 행이 있는지."""
    return one_select(path) + " && " + explain_rows(path, db) + f" | awk -F'\\t' '{awk_cond} {{f=1}} END {{exit !f}}'"


def plan_none(path, awk_cond, db='shop'):
    """EXPLAIN 이 나오고, awk 조건을 만족하는 행이 하나도 없는지."""
    return one_select(path) + " && " + explain_rows(path, db) + f" | awk -F'\\t' 'NF>3 {{n++}} {awk_cond} {{f=1}} END {{exit !(n>0 && !f)}}'"


def handler_reads(path, db='shop', secs=5):
    """학습자 쿼리를 한 번 실행하며 읽은 행 수(Handler_read_* 합). 결과는 버린다."""
    return (f"printf 'FLUSH STATUS; START TRANSACTION READ ONLY; SET STATEMENT max_statement_time={secs} FOR %s; ROLLBACK; "
            "SELECT SUM(VARIABLE_VALUE) FROM information_schema.SESSION_STATUS WHERE VARIABLE_NAME LIKE \"HANDLER_READ%%\";' "
            f"\"{body_of(path)}\" | mariadb -N {db} 2>/dev/null | tail -1")


def reads_below(path, limit, db='shop'):
    return one_select(path) + " && " + data_same() + f" && n=\"$({handler_reads(path, db)})\" && [ -n \"$n\" ] && [ \"$n\" -lt {limit} ]"


# UPDATE·DELETE 를 고치는 문제(명세 "실습 채점 방식" 4 (나)). 학습자 문장은 트랜잭션 안에서 실행하고 반드시 ROLLBACK 한다.
def one_dml(path):
    """파일이 UPDATE 또는 DELETE 한 문장인지. 끝 세미콜론 하나는 허락한다. 주석 줄은 뺀다."""
    return (f"[ -s {path} ] && body=\"$(grep -v '^[[:space:]]*--' {path} | tr '\\n' ' ' | sed 's/[[:space:]]*;[[:space:]]*$//')\" && "
            "case \"$body\" in *';'*) exit 1;; esac && "
            "printf '%s' \"$body\" | grep -qiE '^[[:space:]]*(update|delete)[[:space:]]'")


def dml_plan_none(path, awk_cond, db='shop'):
    """실행하지 않는 EXPLAIN UPDATE/DELETE 가 나오고, awk 조건을 만족하는 행이 없는지."""
    return (one_dml(path) + f" && printf 'EXPLAIN %s' \"{body_of(path)}\" | mariadb -N {db} 2>/dev/null"
            f" | awk -F'\\t' 'NF>3 {{n++}} {awk_cond} {{f=1}} END {{exit !(n>0 && !f)}}'")


def dml_after(path, probe, db='shop', secs=5):
    """트랜잭션 안에서 학습자 문장을 실행하고 probe(SELECT)의 결과를 낸 뒤 ROLLBACK 한다. probe 에는 작은따옴표와 % 를 쓰지 않는다."""
    assert "'" not in probe and '%' not in probe, probe
    return (f"printf 'START TRANSACTION; SET STATEMENT max_statement_time={secs} FOR %s; {probe}; ROLLBACK;' \"{body_of(path)}\" "
            f"| mariadb -N --default-character-set=utf8mb4 {db} 2>/dev/null")


def dml_same(path, probe, name, db='shop'):
    """문장을 실행한 뒤 probe 결과가 기준(REF/name)과 같은지. 기준은 setup 이 원래 문장으로 같은 방식(롤백)으로 만든다."""
    return (one_dml(path) + f" && out=\"$({dml_after(path, probe, db)})\" && [ -n \"$out\" ] && [ -s {REF}/{name} ]"
            f" && printf '%s\\n' \"$out\" | md5sum | cmp -s - {REF}/{name}")


def dml_ref(stmt, probe, name, db='shop', secs=60):
    """probe 는 printf 형식 문자열 안에 들어간다: 작은따옴표와 % 를 쓰지 않는다. 결과가 비면 기준 파일을 만들지 않는다."""
    assert "'" not in probe and '%' not in probe, probe
    return (f"out=\"$(printf 'START TRANSACTION; SET STATEMENT max_statement_time={secs} FOR %s; {probe}; ROLLBACK;' {shq(stmt)} "
            f"| mariadb -N --default-character-set=utf8mb4 {db})\"; [ -n \"$out\" ] && printf '%s\\n' \"$out\" | md5sum > {REF}/{name}")


def dml_reads_below(path, limit, db='shop', secs=5):
    return (one_dml(path) + " && " + data_same() + " && n=\"$(printf 'FLUSH STATUS; START TRANSACTION; SET STATEMENT max_statement_time="
            f"{secs} FOR %s; ROLLBACK; SELECT SUM(VARIABLE_VALUE) FROM information_schema.SESSION_STATUS WHERE VARIABLE_NAME LIKE \"HANDLER_READ%%\";' "
            f"\"{body_of(path)}\" | mariadb -N {db} 2>/dev/null | tail -1)\" && [ -n \"$n\" ] && [ \"$n\" -lt {limit} ]")


def pages_accessed(path, db='shop', secs=5):
    """학습자 쿼리를 ANALYZE FORMAT=JSON 으로 한 번 실행해 표마다 r_engine_stats.pages_accessed 를 더한 값. 항목이 하나도 없으면(오류·시간 초과) 빈 값."""
    return (f"printf 'START TRANSACTION READ ONLY; SET STATEMENT max_statement_time={secs} FOR ANALYZE FORMAT=JSON %s; ROLLBACK;' \"{body_of(path)}\" "
            f"| mariadb -N {db} 2>/dev/null | grep -oE '\"pages_accessed\": [0-9]+' | awk '{{s+=$2; n++}} END {{if (n) print s}}'")


def pages_below(path, limit, db='shop'):
    """읽은 InnoDB 페이지 수(논리 읽기)가 한도 아래인지. 보조 인덱스 → 표 행 찾기(랜덤 액세스)가 Handler 합에 잡히지 않을 때 쓴다."""
    return one_select(path) + " && " + data_same() + f" && n=\"$({pages_accessed(path, db)})\" && [ -n \"$n\" ] && [ \"$n\" -lt {limit} ]"


def rows_locked(stmt, db='shop', iso='REPEATABLE READ', secs=5):
    """정해진 문장을 트랜잭션 안에서 실행하고 그 트랜잭션이 잠근 행 수(INNODB_TRX.trx_rows_locked)를 낸 뒤 ROLLBACK 한다.
    INNODB_TRX 는 0.1초마다 새로 채우는 캐시라 0.3초 기다린 뒤 읽는다. 문장이 실패하면 빈 값."""
    sql = (f"SET SESSION TRANSACTION ISOLATION LEVEL {iso}; START TRANSACTION; SET STATEMENT max_statement_time={secs} FOR {stmt}; DO SLEEP(0.3); "
           "SELECT CONCAT('locked=', trx_rows_locked) FROM information_schema.INNODB_TRX WHERE trx_mysql_thread_id = CONNECTION_ID(); ROLLBACK;")
    return f"mariadb -N {db} -e {shq(sql)} 2>/dev/null | sed -n 's/^locked=//p'"


def locks_below(stmt, limit, db='shop'):
    return f"n=\"$({rows_locked(stmt, db)})\" && [ -n \"$n\" ] && [ \"$n\" -lt {limit} ]"


def WORKLOAD(stmts, db='shop'):
    """느린 쿼리 로그를 켜고(long_query_time=0, 실행계획 요약 포함) 앱이 돈 것처럼 문장들을 실행한 뒤 로그를 끄고 ~/tune/slow.log 로 복사한다.
    stmts 는 SQL 문장 목록(끝 세미콜론 없이). setup 끝(SETUP 의 ref 자리)에서 쓴다."""
    body = ";\n".join(stmts) + ";\n"
    return ("mkdir -p /var/log/mysql /root/tune; chown mysql /var/log/mysql; rm -f /var/log/mysql/slow.log; "
            "mariadb -e \"SET GLOBAL slow_query_log_file='/var/log/mysql/slow.log', long_query_time=0, log_slow_verbosity='query_plan', slow_query_log=1\"; "
            + put('/srv/.workload.sql', body) + f"; mariadb -N {db} < /srv/.workload.sql > /dev/null; rm -f /srv/.workload.sql; "
            "mariadb -e 'SET GLOBAL slow_query_log=0, long_query_time=10'; cp /var/log/mysql/slow.log /root/tune/slow.log")
