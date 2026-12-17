# SQL 튜닝 분야(세트 1600~1649) 실습 공통 도구. docs/specs/spec_sql_tuning_category.md "실습 채점 방식".
# - 데이터: setup 이 SEQUENCE 엔진(seq_1_to_N)과 결정적인 식으로 만든다(무작위 없음). 표마다 STATS_SAMPLE_PAGES 를 크게 두고 마지막에 ANALYZE.
# - 채점: 실행 시간이 아니라 EXPLAIN(실행하지 않음)·Handler_read 카운터·결과 대조로 한다. 학습자 쿼리 파일은 SELECT 한 문장만 받는다.
# - 기준 결과는 setup 이 /var/lib/etude-tune(700)에 둔다. 학습자가 바꿀 수 있는 표에서 기대값을 다시 계산하지 않는다.
import base64
from gen_pilot_sets import DBUP, CLEAN, chk

REF = '/var/lib/etude-tune'  # 기준 결과 폴더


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
    return ("umask 022; " + DBUP + "; " + sqlrun(sql) + f"; rm -rf {REF}; mkdir -p {REF}; chmod 700 {REF}{tail}; " + CLEAN
            + "; mkdir -p /root/tune")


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
    return one_select(path) + f" && n=\"$({handler_reads(path, db)})\" && [ -n \"$n\" ] && [ \"$n\" -lt {limit} ]"
