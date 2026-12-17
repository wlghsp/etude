import sys, os, base64; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 962: performance_schema 로 가장 비싼 쿼리 찾기 (단원 20 "MariaDB 운영"). 책 기반 보강 백로그 3번(docs/research/db_book_backlog_2026-12-03.md).
# 근거(개념만, 문장은 옮기지 않음): High Performance MySQL 4판 3장(Performance Schema: 켜기, 쿼리 요약표, 총 시간과 평균, 읽은 행과 보낸 행).
# 비교한 세트: 402(슬로우 로그 퀴즈)·506(슬로우 로그·dumpslow)·513(느린 쿼리 폭주)·559·768(상태 변수)·747:5(userstat 로 안 쓰는 인덱스).
#   DB 검색: events_statements·summary_by_digest·DIGEST·SUM_TIMER_WAIT 0건. performance_schema 는 상태 변수·락 표 맥락에서만 나온다.
# 새 각도:
#  1 performance_schema 는 시작할 때만 켤 수 있다(읽기 전용 변수). 동료가 만든 설정 파일이 누구나 쓸 수 있는 권한(666)이라 서버가 통째로 무시했다
#  2 쿼리 요약표에서 "총 시간이 가장 큰 쿼리" 와 "한 번이 가장 느린 쿼리" 가 다르다: 자주 불리는 가벼운 쿼리가 서버 시간을 가장 많이 먹는다
#  3 읽은 행 / 보낸 행 비율로 인덱스가 필요한 쿼리를 확인하고 고친 뒤, 요약표를 비우고 다시 재서 효과를 확인
# 채점: 기대값은 채점 때 요약표에서 다시 읽는다. 3번은 채점기가 요약표를 비우고 앱 쿼리를 다시 돌려 잰다.

def put(path, text):
    return f"echo {base64.b64encode(text.encode()).decode()} | base64 -d > {path}"
def sqlrun(sql):
    return put('/srv/.lab_setup.sql', sql) + "; mariadb --default-character-set=utf8mb4 < /srv/.lab_setup.sql; rm -f /srv/.lab_setup.sql"
def seq(n): return f"WITH RECURSIVE s(n) AS (SELECT 1 UNION ALL SELECT n+1 FROM s WHERE n<{n}) "
def val(expr_sql):
    return f'"$(mariadb -N -e "{expr_sql}" 2>/dev/null)"'
def eqv(label, sql, expected):
    return chk(label, f"[ {val(sql)} = '{expected}' ]")

PSCNF = '/etc/mysql/mariadb.conf.d/70-perf.cnf'
PS_ON = put(PSCNF, "[mysqld]\nperformance_schema=ON\n") + f"; chmod 644 {PSCNF}"
DATA = ("SET max_recursive_iterations=1000000; DROP DATABASE IF EXISTS shop; CREATE DATABASE shop; USE shop; "
        "CREATE TABLE products (id INT PRIMARY KEY, name VARCHAR(40) NOT NULL, category INT NOT NULL, price INT NOT NULL, KEY k_cat (category)) ENGINE=InnoDB; "
        "INSERT INTO products " + seq(20000) + "SELECT n, CONCAT('p',n), n%50, n%1000 FROM s; "
        "CREATE TABLE orders (id INT PRIMARY KEY, customer_id INT NOT NULL, product_id INT NOT NULL, created_at DATETIME NOT NULL, amount INT NOT NULL, coupon VARCHAR(12) NULL) ENGINE=InnoDB; "
        "INSERT INTO orders " + seq(200000) + "SELECT n, n%7000, n%20000+1, '2026-01-01' + INTERVAL n MINUTE, n%997, IF(n%100=0, CONCAT('C',n), NULL) FROM s; ANALYZE TABLE products, orders;")
# 앱이 보내는 쿼리를 흉내 낸 스크립트: 상품 조회(가벼움, 자주), 쿠폰 사용 확인(인덱스 없음, 자주), 고객별 매출 보고서(무거움, 가끔)
APP = ("#!/bin/sh\n# 지난 1분 동안 앱이 shop 에 보낸 쿼리를 흉내 낸다\n"
       "i=1; while [ $i -le 200 ]; do\n"
       "  echo \"SELECT name, price FROM products WHERE id = $i;\"\n"
       "  echo \"SELECT COUNT(*) FROM orders WHERE coupon = 'C$((i*100))';\"\n"
       "  i=$((i+1)); done | mariadb shop >/dev/null\n"
       "for i in 1 2; do echo \"SELECT customer_id, SUM(amount) s FROM orders GROUP BY customer_id ORDER BY s DESC LIMIT 10;\"; done | mariadb shop >/dev/null\n")
RESTART = "mysqladmin shutdown >/dev/null 2>&1; for i in $(seq 1 40); do mariadb -e 'select 1' >/dev/null 2>&1 || break; sleep 0.5; done; " + DBUP
def SETUP(ps_on, run_app=True, pre=''):
    s = pre + DBUP + "; " + sqlrun(DATA) + "; mkdir -p /srv/lab; " + put('/srv/lab/app.sh', APP) + "; chmod 755 /srv/lab/app.sh; "
    if ps_on:
        s += PS_ON + "; " + RESTART + "; "
    if run_app:
        s += "mariadb -e 'TRUNCATE performance_schema.events_statements_summary_by_digest' 2>/dev/null; sh /srv/lab/app.sh; "
    return s + CLEAN

b = SetBuilder(962, 'performance_schema 로 가장 비싼 쿼리 찾기: 켜기, 쿼리 요약표, 총 시간과 평균, 읽은 행과 보낸 행',
               '슬로우 로그는 기준 시간보다 느린 쿼리만 남기지만, 서버 시간을 가장 많이 먹는 쿼리는 하나하나는 빠른데 아주 자주 불리는 쿼리인 경우가 많습니다. '
               'performance_schema 를 켜고, 같은 모양의 쿼리를 묶어 세는 요약표에서 총 시간과 평균 시간이 가장 큰 쿼리를 구별하고, 읽은 행과 돌려준 행의 비율로 인덱스가 필요한 쿼리를 찾아 고친 뒤 효과를 다시 잽니다.',
               'linux-db', '데이터베이스', 20, 133, '📊',
               [{"title": "Performance Schema 개요", "url": "https://mariadb.com/kb/en/performance-schema-overview/"},
                {"title": "events_statements_summary_by_digest 표", "url": "https://mariadb.com/kb/en/performance-schema-events_statements_summary_by_digest-table/"},
                {"title": "옵션 파일 (my.cnf)", "url": "https://mariadb.com/kb/en/configuring-mariadb-with-option-files/"}], 962)
b.use_case = 'DB 서버가 바쁜데 슬로우 로그에는 남는 것이 없을 때, 서버 시간을 가장 많이 쓰는 쿼리를 찾아 고칠 때'

# ---------------------------------------------------------------- 1 켜기
b.nt('performance_schema 를 켰는데 재시작하니 여전히 꺼져 있다',
     '쿼리별 통계를 보려고 동료가 `performance_schema` 를 켜 두었다고 합니다. 설정 파일 `/etc/mysql/mariadb.conf.d/70-perf.cnf` 를 만들고 서버를 재시작했는데, `SELECT @@performance_schema` 는 여전히 0 입니다.\n\n'
     '원인을 찾아 고치고, **서버를 다시 시작해도 켜진 채로 유지되도록** 하면서 지금 서버에서도 켜져 있게 하세요. '
     '서버 재시작은 `mysqladmin shutdown` 으로 끄고 `nohup mysqld_safe >/dev/null 2>&1 &` 로 다시 켭니다.',
     '이 변수는 서버가 돌아가는 중에는 `SET GLOBAL` 로 바꿀 수 없어 설정 파일과 재시작이 필요합니다. 서버가 설정 파일을 실제로 읽는지는 `my_print_defaults --mysqld` 로 확인할 수 있습니다. 그때 나오는 경고와 파일 권한(`ls -l`)을 함께 보세요.',
     "cat /etc/mysql/mariadb.conf.d/70-perf.cnf        # [mysqld] performance_schema=ON 은 맞게 적혀 있다\n"
     "my_print_defaults --mysqld | grep performance    # 경고: World-writable config file ... is ignored\n"
     "ls -l /etc/mysql/mariadb.conf.d/70-perf.cnf      # -rw-rw-rw-\n"
     "chmod 644 /etc/mysql/mariadb.conf.d/70-perf.cnf\n"
     "my_print_defaults --mysqld | grep performance    # --performance_schema=ON\n"
     "mysqladmin shutdown; nohup mysqld_safe >/dev/null 2>&1 &\n"
     "sleep 3; mariadb -N -e 'SELECT @@performance_schema'   # 1\n\n"
     "# performance_schema 는 서버가 시작할 때 메모리를 잡아 두는 기능이라 실행 중에는 켤 수 없다(SET GLOBAL 은 ERROR 1238 읽기 전용).\n"
     "# 누구나 고칠 수 있는 설정 파일(world-writable)은 다른 사용자가 서버 설정을 바꿀 수 있어 위험하므로, 서버와 도구가 경고를 내고 그 파일을 통째로 무시한다.\n"
     "# 그래서 내용이 맞아도 적용되지 않았다. 설정 파일은 644 처럼 소유자만 쓸 수 있게 둔다",
     SETUP(False, run_app=False, pre=put(PSCNF, "[mysqld]\nperformance_schema=ON\n") + f"; chmod 666 {PSCNF}; "),
     [chk('지금 서버에서 performance_schema 가 켜져 있다', "[ " + val("SELECT @@performance_schema") + " = 1 ]"),
      chk('서버가 읽는 설정에 performance_schema 가 켜짐으로 들어 있다 (재시작해도 유지)',
          "my_print_defaults --mysqld 2>/dev/null | tr 'A-Z-' 'a-z_' | grep -Eq '^__performance_schema(=(on|1|true))?$' && ! my_print_defaults --mysqld 2>/dev/null | tr 'A-Z-' 'a-z_' | grep -Eq '^__performance_schema=(off|0|false)$'"),
      chk('상품·주문 데이터가 그대로다', "[ " + val("SELECT CONCAT((SELECT COUNT(*) FROM shop.products),':',(SELECT COUNT(*) FROM shop.orders))") + " = '20000:200000' ]")])

# ---------------------------------------------------------------- 2 총 시간 vs 평균
FILT = "schema_name='shop' AND count_star >= 2 AND digest_text NOT LIKE '%performance_schema%' AND digest_text NOT LIKE '%information_schema%' AND digest_text NOT LIKE '%sys%'"
TOPQ = lambda col: f"SELECT digest FROM performance_schema.events_statements_summary_by_digest WHERE {FILT} ORDER BY {col} DESC LIMIT 1"
b.nt('서버가 바쁜데 슬로우 로그는 비어 있다: 시간을 가장 많이 쓴 쿼리 찾기',
     'DB 서버의 CPU 가 계속 높은데 슬로우 로그(기준 1초)에는 아무것도 없습니다. performance_schema 는 켜져 있고, 방금 앱이 1분 동안 보낸 쿼리(`/srv/lab/app.sh`)의 통계가 쌓여 있습니다.\n\n'
     '`performance_schema` 의 **쿼리 모양별 요약표**에서 `shop` 데이터베이스에 온 쿼리 중\n\n'
     '1. **모든 실행 시간을 합친 총 시간**이 가장 큰 쿼리\n2. **한 번 실행할 때의 평균 시간**이 가장 큰 쿼리\n\n'
     '를 찾아, 각각의 **다이제스트 값**(쿼리 모양마다 붙는 해시, 32자리)을 `/tmp/q2.txt` 첫째 줄과 둘째 줄에 적으세요. 통계가 바뀌지 않도록 `shop` 에는 다른 쿼리를 보내지 말고 `performance_schema` 만 조회하세요.',
     '`performance_schema` 에서 이름에 `summary_by_digest` 가 들어간 표를 찾아보세요. 값만 다른 같은 모양의 쿼리를 한 줄로 묶어 실행 횟수(`COUNT_STAR`)와 시간 합계·평균을 보여 줍니다. 시간은 피코초(1조 분의 1초) 단위입니다.',
     "mariadb -e \"SELECT digest, LEFT(digest_text,60) q, count_star, ROUND(sum_timer_wait/1e12,3) total_s, ROUND(avg_timer_wait/1e12,4) avg_s FROM performance_schema.events_statements_summary_by_digest WHERE schema_name='shop' ORDER BY sum_timer_wait DESC\"\n"
     "mariadb -N -e \"SELECT digest FROM performance_schema.events_statements_summary_by_digest WHERE schema_name='shop' ORDER BY sum_timer_wait DESC LIMIT 1\" > /tmp/q2.txt\n"
     "mariadb -N -e \"SELECT digest FROM performance_schema.events_statements_summary_by_digest WHERE schema_name='shop' ORDER BY avg_timer_wait DESC LIMIT 1\" >> /tmp/q2.txt\n\n"
     "# 총 시간 1위는 쿠폰 확인 쿼리다. 한 번에 0.01초 남짓이라 슬로우 로그 기준(1초)에 걸리지 않지만 200번 불려 서버 시간을 가장 많이 썼다.\n"
     "# 평균 1위는 고객별 매출 보고서다. 한 번은 가장 느리지만 두 번뿐이라 합계는 작다. 서버 부하를 줄이려면 총 시간 1위부터 고친다.\n"
     "# 다이제스트는 값(숫자·문자열)을 ? 로 바꾼 쿼리 모양의 해시라, coupon = 'C100' 과 'C200' 이 한 줄로 묶인다",
     SETUP(True),
     [chk('두 줄에 다이제스트 값이 적혀 있다', "[ \"$(grep -cE '^[[:space:]]*[0-9a-f]{32}[[:space:]]*$' /tmp/q2.txt 2>/dev/null)\" = 2 ] && [ \"$(wc -l < /tmp/q2.txt)\" -le 2 ]"),
      chk('첫째 줄이 총 시간이 가장 큰 쿼리다', f"[ \"$(sed -n 1p /tmp/q2.txt | tr -d ' \\t')\" = {val(TOPQ('sum_timer_wait'))} ]"),
      chk('둘째 줄이 평균 시간이 가장 큰 쿼리다', f"[ \"$(sed -n 2p /tmp/q2.txt | tr -d ' \\t')\" = {val(TOPQ('avg_timer_wait'))} ]")])

# ---------------------------------------------------------------- 3 읽은 행 / 보낸 행
COUPQ = "SELECT COUNT(*) FROM orders WHERE coupon = 'C%d'"
b.nt('총 시간 1위 쿼리 고치고, 통계를 비운 뒤 다시 재서 확인하기',
     '2번에서 찾은 총 시간 1위 쿼리는 **한 번에 1줄을 돌려주려고 몇 줄을 읽는지**(읽은 행 ÷ 보낸 행)를 보면 왜 비싼지 알 수 있습니다. 앱이 보낸 쿼리의 통계가 요약표에 쌓여 있습니다.\n\n'
     '이 쿼리가 **실행마다 읽는 행이 10줄 이하**가 되도록 `shop` 의 표를 고치세요(쿼리는 앱 코드라 바꿀 수 없습니다). 고친 뒤에는 요약표를 비우고 `/srv/lab/app.sh` 를 다시 돌려 효과를 직접 확인해 보세요. 주문 데이터는 그대로여야 합니다.',
     '요약표의 `SUM_ROWS_EXAMINED`(읽은 행)와 `SUM_ROWS_SENT`(보낸 행)를 실행 횟수로 나눠 보세요. 조건에 쓰인 열에 무엇이 없는지 `SHOW INDEX` 로 확인합니다. 요약표는 `TRUNCATE` 로 비울 수 있습니다.',
     "mariadb -e \"SELECT LEFT(digest_text,60) q, count_star, sum_rows_examined/count_star exam_per_call, sum_rows_sent/count_star sent_per_call FROM performance_schema.events_statements_summary_by_digest WHERE schema_name='shop' ORDER BY sum_timer_wait DESC LIMIT 3\"\n"
     "mariadb shop -e \"ALTER TABLE orders ADD INDEX k_coupon (coupon)\"\n"
     "mariadb -e 'TRUNCATE performance_schema.events_statements_summary_by_digest'\n"
     "sh /srv/lab/app.sh\n"
     "mariadb -e \"SELECT LEFT(digest_text,60) q, count_star, ROUND(sum_timer_wait/1e12,3) total_s, sum_rows_examined/count_star exam_per_call FROM performance_schema.events_statements_summary_by_digest WHERE schema_name='shop' ORDER BY sum_timer_wait DESC\"\n\n"
     "# 고치기 전: 쿠폰 확인 한 번에 주문 20만 줄을 읽고 1줄을 보낸다(전체 읽기). coupon 에 인덱스를 걸면 한 번에 1줄만 읽는다.\n"
     "# 요약표는 서버가 켜진 뒤로 계속 쌓이므로, 고친 효과를 보려면 비우고 같은 부하를 다시 돌려 비교한다. 이제 총 시간 1위는 보고서 쿼리로 바뀐다",
     SETUP(True),
     [chk('쿠폰 확인 쿼리가 실행마다 읽는 행이 10줄 이하다 (요약표를 비우고 다시 잼)',
          "mariadb -e 'TRUNCATE performance_schema.events_statements_summary_by_digest' 2>/dev/null || exit 1; "
          "for i in 3 7 11 19 23; do echo \"" + COUPQ.replace('%d', '$((i*100))') + ";\"; done | mariadb shop >/dev/null 2>&1 || exit 1; "
          "r=$(mariadb -N -e \"SELECT CONCAT(count_star,' ',sum_rows_examined) FROM performance_schema.events_statements_summary_by_digest WHERE schema_name='shop' AND digest_text LIKE '%coupon%' AND digest_text NOT LIKE '%performance_schema%'\" 2>/dev/null | head -1); "
          "set -- $r; [ \"$1\" = 5 ] && [ \"$2\" -le 50 ]"),
      chk('쿠폰 확인 결과가 그대로다', f"[ \"$(mariadb -N shop -e \"{COUPQ % 1000}; {COUPQ % 1050}\" 2>/dev/null | tr '\\n' ' ')\" = '1 0 ' ]"),
      eqv('주문 20만 건이 그대로다', "SELECT CONCAT(COUNT(*),':',SUM(amount),':',COUNT(coupon)) FROM shop.orders", f"200000:{sum(n % 997 for n in range(1, 200001))}:2000")])

# ---------------------------------------------------------------- 객관식·빈칸·순서
b.choice('다이제스트가 같은 쿼리',
         '쿼리 요약표는 "쿼리 모양" 마다 한 줄입니다. 아래 네 쿼리 중 **나머지 셋과 다른 줄**로 묶이는 것은?',
         '요약표를 만들 때 서버가 쿼리에서 무엇을 ? 로 바꾸는지, 무엇은 그대로 두는지 생각해 보세요.',
         ["SELECT COUNT(*) FROM orders WHERE coupon = 'C100' AND amount > 0", "SELECT COUNT(*) FROM orders WHERE coupon = 'SPRING-SALE-2026-C200'", "SELECT COUNT(*) FROM orders WHERE coupon = 'WELCOME-C300'", "select count(*) from orders where coupon = 'VIP-ONLY-C999'"], 0,
         "다이제스트는 숫자·문자열 같은 값을 `?` 로 바꾸고 공백·대소문자를 정리한 쿼리 모양의 해시입니다. 그래서 값만 다른 첫 번째·두 번째와 소문자로 쓴 네 번째는 값의 길이와 상관없이 모두 `SELECT COUNT ( * ) FROM orders WHERE coupon = ?` 한 줄로 묶이고, 조건이 하나 더 붙은 세 번째는 모양이 달라 다른 줄이 됩니다. 덕분에 값이 매번 바뀌는 앱 쿼리를 모양별로 모아 횟수와 시간을 합산할 수 있습니다. 반대로 같은 일을 하는 쿼리라도 조건 순서나 열 목록이 다르면 다른 줄로 나뉩니다.")
b.choice('슬로우 로그 대신 요약표를 볼 때',
         '슬로우 로그(`long_query_time` 1초)와 performance_schema 쿼리 요약표가 모두 켜져 있습니다. 서버 CPU 가 높은 원인을 찾을 때 **요약표가 슬로우 로그보다 나은 점**으로 맞는 것은?',
         '2번 과제에서 총 시간 1위였던 쿼리가 슬로우 로그에 남았을지 생각해 보세요.',
         ['기준보다 빠른 쿼리도 모양별로 횟수와 시간이 쌓여, 자주 불리는 가벼운 쿼리를 찾을 수 있다',
          '요약표는 서버를 재시작해도 디스크에 남아 있으므로 지난주 기록까지 꺼내 볼 수 있다',
          '요약표를 켜 두면 서버가 느린 쿼리를 찾아 필요한 인덱스를 알아서 만들어 준다',
          '요약표는 쿼리의 실제 값까지 모두 남기므로 어느 쿠폰 번호가 느렸는지 알 수 있다'], 0,
         '슬로우 로그는 기준보다 느린 실행만 한 줄씩 남기므로 0.01초짜리 쿼리 수천 번은 보이지 않습니다. 요약표는 모든 실행을 모양별로 합산해서 "총 시간" 순으로 볼 수 있습니다. 대신 요약표는 메모리에만 있어 재시작하면 비워지고(오래 보려면 주기적으로 떠 두어야 합니다), 값을 `?` 로 바꿔 묶으므로 어떤 값이 느렸는지는 남지 않습니다(그때는 슬로우 로그나 `events_statements_history` 를 봅니다). 인덱스를 알아서 만들어 주는 기능은 없습니다.')
b.fill('시간 열을 초로 바꾸기',
       '요약표의 시간 열은 피코초 단위입니다. 총 시간을 **초**로 보려면 빈칸에 어떤 수로 나눠야 할까요?',
       '1초 = 1,000 밀리초 = 1,000,000 마이크로초 = 1,000,000,000 나노초, 그다음 단위입니다.',
       "SELECT LEFT(digest_text, 50), count_star, ROUND(sum_timer_wait / {0}, 3) AS total_s FROM performance_schema.events_statements_summary_by_digest ORDER BY sum_timer_wait DESC LIMIT 5;",
       ['1e12', '1e9', '1e6', '1000', '60'], [0],
       '피코초는 1조 분의 1초(10의 -12제곱)라서 `1e12`(10의 12제곱)로 나누면 초가 됩니다. `1e9` 로 나누면 밀리초가 됩니다. `sys` 데이터베이스의 `statement_analysis` 보기는 같은 표를 사람이 읽기 좋은 단위(ms, s)로 바꿔 보여 줍니다.')
b.order('바쁜 DB 서버에서 비싼 쿼리를 고치는 순서',
        'DB 서버가 계속 바쁩니다. performance_schema 는 켜져 있습니다. 비싼 쿼리를 찾아 고치고 효과를 확인하는 흐름을 순서대로 놓으세요.',
        '고친 효과를 숫자로 비교하려면 고치기 전에 무엇을 해 두어야 할지 생각해 보세요.',
        ['고친 뒤에 요약표를 비우고 같은 부하로 다시 쌓인 숫자를 고치기 전 기록과 비교한다',
         '그 쿼리의 실행마다 읽은 행과 보낸 행, EXPLAIN 을 보고 원인(인덱스 없음 등)을 찾는다',
         '요약표를 총 시간 순으로 보고 1위 쿼리의 횟수·총 시간·평균을 기록해 둔다',
         '원인에 맞게 인덱스를 더하는 등 가장 작은 변경으로 고친다'], [2, 1, 3, 0],
        '먼저 총 시간 순으로 대상을 정하고 숫자를 기록해 둬야 나중에 비교할 수 있습니다. 읽은 행 ÷ 보낸 행과 EXPLAIN 으로 원인을 확인한 뒤 고치고, 요약표는 켜진 뒤로 계속 쌓이므로 비운 뒤 같은 조건에서 다시 재야 효과를 정확히 볼 수 있습니다(3번 과제).')

if __name__ == '__main__':
    preview(b)
