import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
from sqlt_lab import (SETUP, SHOP, ANALYZED, put, save_ref, same_result, reads_below, pages_below, one_select, body_of, data_same,
                      dml_ref, dml_same, dml_reads_below, dml_after, REF)
# 세트 1639: 튜닝 종합 사례 5 — 운영 화면과 배치 (SQL 튜닝 단원 178, 1634 뒤. 실습 비율 보강 두 번째 바퀴). docs/specs/spec_sql_tuning_category.md
# 데이터: sqlt_lab.SHOP. etude-linux-db(MariaDB 10.6.23)에서 잰 값(2026-12-18):
#  1 문의 목록 SELECT * (본문 TEXT 약 10KB 라 행 밖 페이지에 저장) 최근 200건 → pages_accessed 1205 / 화면에 쓰는 열만 5. 한도 100
#  2 created_at >= '2026-12-20T00:00:00.000+09:00' (앱이 보낸 ISO 문자열) → 경고 1292, ix_created 를 범위로 못 쓰고 PK 를 훑어 Handler 합 500001
#    / '2026-12-20 00:00:00' → range 15, 결과 같음. 한도 1000
#  3 로그 40만 건에서 오래된 것 1000건씩 지우는 한 번(ORDER BY created_at LIMIT 1000) → filesort, Handler 합 401001
#    / (created_at) 인덱스 1008. ORDER BY id 도 첫 번은 1000 이지만 마지막 번(남은 행 < 1000)은 표 전체를 읽는다. 한도 5000
#  4 일별 집계를 밤마다 전체 다시 계산(INSERT ... SELECT ... GROUP BY ... ON DUPLICATE KEY UPDATE) → Handler 합 100만 / 바뀐 날(12/19 이후)만 → 3천 미만. 한도 20000
# 겹침: 선두 열을 IN 으로 채우는 스킵 스캔 흉내는 1605·1606 에 있어 넣지 않았다. 4 의 "바뀐 구간만 다시 집계" 는 1615 빈칸 문제에서 개념으로 다뤘고, 여기서는 직접 고쳐 잰다. DB 분야 687 은 업서트 문법을 다룬다.


def one_ins(path):
    """파일이 INSERT 또는 REPLACE 한 문장인지. 끝 세미콜론 하나는 허락한다. 주석 줄은 뺀다."""
    return (f"[ -s {path} ] && body=\"$(grep -v '^[[:space:]]*--' {path} | tr '\\n' ' ' | sed 's/[[:space:]]*;[[:space:]]*$//')\" && "
            "case \"$body\" in *';'*) exit 1;; esac && "
            "printf '%s' \"$body\" | grep -qiE '^[[:space:]]*(insert|replace)[[:space:]]'")


def ins_same(path, probe, name):
    return (one_ins(path) + f" && out=\"$({dml_after(path, probe)})\" && [ -n \"$out\" ] && [ -s {REF}/{name} ]"
            f" && printf '%s\\n' \"$out\" | md5sum | cmp -s - {REF}/{name}")


def ins_reads_below(path, limit):
    return (one_ins(path) + " && " + data_same() + " && n=\"$(printf 'FLUSH STATUS; START TRANSACTION; SET STATEMENT max_statement_time=5 FOR %s; ROLLBACK; "
            "SELECT SUM(VARIABLE_VALUE) FROM information_schema.SESSION_STATUS WHERE VARIABLE_NAME LIKE \"HANDLER_READ%%\";' "
            f"\"{body_of(path)}\" | mariadb -N shop 2>/dev/null | tail -1)\" && [ -n \"$n\" ] && [ \"$n\" -lt {limit} ]")


Q1 = "SELECT * FROM tickets WHERE status = 'O' ORDER BY id DESC LIMIT 200"
REF1 = "SELECT id, cust_id, title, status, created_at FROM tickets WHERE status = 'O' ORDER BY id DESC LIMIT 200"
BASE1 = (SHOP + "CREATE TABLE tickets (id INT PRIMARY KEY, cust_id INT NOT NULL, title VARCHAR(60) NOT NULL, status CHAR(1) NOT NULL, "
         "created_at DATETIME NOT NULL, body TEXT NOT NULL, KEY ix_cust (cust_id)) ENGINE=InnoDB; "
         "INSERT INTO tickets SELECT seq, (seq * 11) % 5000, CONCAT('문의 ', seq), ELT(1 + seq % 3, 'O', 'W', 'C'), '2026-06-01' + INTERVAL seq * 7 MINUTE, "
         "REPEAT(CONCAT('본문', seq % 10), 1500) FROM seq_1_to_6000; " + ANALYZED('tickets'))

Q2 = "SELECT id, cust_id, status, amount FROM orders WHERE created_at >= '2026-12-20T00:00:00.000+09:00' ORDER BY id"
REF2 = "SELECT id, cust_id, status, amount FROM orders WHERE created_at >= '2026-12-20 00:00:00' ORDER BY id"
BASE2 = SHOP + "CREATE INDEX ix_created ON orders (created_at); " + ANALYZED('orders')

U3 = "DELETE FROM access_log WHERE created_at < '2026-10-01' ORDER BY created_at LIMIT 1000"
P3 = "SELECT COUNT(*), MIN(id), MAX(id), MIN(created_at) FROM access_log"
BASE3 = (SHOP + "CREATE TABLE access_log (id BIGINT PRIMARY KEY AUTO_INCREMENT, user_id INT NOT NULL, path VARCHAR(40) NOT NULL, created_at DATETIME NOT NULL) ENGINE=InnoDB; "
         "INSERT INTO access_log (user_id, path, created_at) SELECT seq % 50000, CONCAT('/p/', seq % 300), '2026-09-01' + INTERVAL (seq * 26) SECOND FROM seq_1_to_400000; "
         + ANALYZED('access_log'))

U4 = ("INSERT INTO daily_stats SELECT DATE(created_at), status, COUNT(*), SUM(amount) FROM orders GROUP BY 1, 2 "
      "ON DUPLICATE KEY UPDATE cnt = VALUES(cnt), total = VALUES(total)")
P4 = "SELECT * FROM daily_stats ORDER BY day, status"
BASE4 = (SHOP + "CREATE INDEX ix_created ON orders (created_at); "
         "CREATE TABLE daily_stats (day DATE NOT NULL, status CHAR(1) NOT NULL, cnt INT NOT NULL, total BIGINT NOT NULL, PRIMARY KEY (day, status)) ENGINE=InnoDB; "
         "INSERT INTO daily_stats SELECT DATE(created_at), status, COUNT(*), SUM(amount) FROM orders WHERE created_at < '2026-12-19' GROUP BY 1, 2; "
         + ANALYZED('orders', 'daily_stats'))
HANDLER = "SHOW SESSION STATUS LIKE 'Handler_read%';"
PAGES = "grep -o '\"pages_accessed\": [0-9]*'"

b = SetBuilder(1639, '튜닝 종합 사례 5: 운영 화면과 배치 — 목록의 SELECT *, 시간대가 붙은 시각 문자열, 조금씩 지우는 정리 작업, 매일 전부 다시 세는 집계',
               '운영 중인 화면 둘과 배치 둘에서 흔히 보는 낭비를 잽니다. 큰 본문까지 읽어 오는 목록, 시간대 꼬리가 붙은 시각 문자열, '
               '1000건 지우려고 40만 건을 정렬하는 정리 작업, 바뀐 날은 이틀뿐인데 1년치를 다시 세는 집계를 같은 결과로 고칩니다.',
               'linux-db', 'SQL 튜닝', 178, 50, '🧰',
               [{"title": "InnoDB DYNAMIC 행 형식 (행 밖 저장)", "url": "https://mariadb.com/kb/en/innodb-dynamic-row-format/"},
                {"title": "DELETE ... ORDER BY ... LIMIT", "url": "https://mariadb.com/kb/en/delete/"},
                {"title": "INSERT ON DUPLICATE KEY UPDATE", "url": "https://mariadb.com/kb/en/insert-on-duplicate-key-update/"},
                {"title": "DATETIME", "url": "https://mariadb.com/kb/en/datetime/"}], 1639)
b.use_case = '목록 화면이나 야간 배치가 하는 일에 비해 너무 많이 읽을 때'

b.nt('목록 화면의 SELECT *',
     f'문의 6천 건 `shop.tickets` 의 본문(`body`)은 한 건에 약 10KB 입니다. 상담 화면의 "열린 문의" 목록 `~/tune/q1.sql` 입니다.\n\n```sql\n{Q1};\n```\n\n'
     '목록에는 **id, cust_id, title, status, created_at** 다섯 열만 보이고 본문은 누를 때 따로 읽습니다. '
     '`~/tune/q1.sql` 을 목록에 필요한 다섯 열을 **이 순서로** 내도록 고쳐, 읽은 페이지 합(`ANALYZE FORMAT=JSON` 의 `pages_accessed`)이 **100 미만**이 되게 하세요. 행과 순서는 그대로입니다.',
     '페이지 하나는 16KB 입니다. 한 행이 그보다 크면 InnoDB 는 큰 열을 행 밖의 별도 페이지에 두고 행에는 가리키는 값만 남깁니다. 그 열을 고르지 않으면 그 페이지를 읽지 않습니다.',
     f"cd ~/tune\nmariadb shop -e \"ANALYZE FORMAT=JSON $(cat q1.sql)\" | {PAGES}   # 1200여\n"
     f"cat > q1.sql <<'EOF'\n{REF1};\nEOF\n"
     f"mariadb shop -e \"ANALYZE FORMAT=JSON $(cat q1.sql)\" | {PAGES}   # 한 자리",
     SETUP(BASE1, save_ref('q1', REF1)) + '; ' + put('/root/tune/q1.sql', Q1 + ';\n'),
     [chk('목록에 필요한 다섯 열을 같은 행·순서로 낸다', same_result('/root/tune/q1.sql', 'q1')),
      chk('읽은 페이지 합이 100 미만이다', pages_below('/root/tune/q1.sql', 100))])

b.nt('앱이 보낸 시각 문자열',
     f'오늘 들어온 주문을 보여 주는 관리 화면의 쿼리를 로그에서 옮겨 온 `~/tune/q2.sql` 입니다. 앱의 날짜 라이브러리가 시각을 ISO 8601 문자열(시간대 `+09:00` 포함)로 넣었습니다.\n\n```sql\n{Q2};\n```\n\n'
     '`shop.orders` 에는 `ix_created (created_at)` 인덱스가 있고, created_at 은 한국 시각으로 저장돼 있습니다. 결과는 맞게 나오는데 표를 처음부터 끝까지 읽습니다. '
     '실행한 뒤 `SHOW WARNINGS` 를 보세요. `~/tune/q2.sql` 을 같은 결과를 내면서 실제로 읽은 행(`FLUSH STATUS` 뒤 `Handler_read%` 합)이 **1000 미만**이 되게 고치세요.',
     'MariaDB 10.6 의 DATETIME 은 시간대를 모릅니다. 시각으로 읽을 수 없는 꼬리가 붙은 문자열은 옵티마이저가 인덱스 범위의 경계 값으로 쓰지 못합니다. 열과 같은 모양의 값을 주면 됩니다.',
     f"cd ~/tune\nmariadb shop -e \"$(cat q2.sql) SHOW WARNINGS\" | tail -2   # 1292 Truncated incorrect datetime value\n"
     f"mariadb shop -e \"EXPLAIN $(cat q2.sql)\"   # type index: 범위가 아니라 처음부터 훑는다\n"
     f"cat > q2.sql <<'EOF'\n{REF2};\nEOF\n"
     f"mariadb shop -e \"FLUSH STATUS; $(cat q2.sql) {HANDLER}\" | tail -7   # 10여",
     SETUP(BASE2, save_ref('q2', Q2)) + '; ' + put('/root/tune/q2.sql', Q2 + ';\n'),
     [chk('결과가 원래 쿼리와 같다', same_result('/root/tune/q2.sql', 'q2')),
      chk('실제로 읽은 행이 1000 미만이다', reads_below('/root/tune/q2.sql', 1000))])

b.nt('1000건 지우려고 40만 건을 정렬한다',
     f'접속 기록 40만 건 `shop.access_log` 에서 10월 이전 기록을 서비스에 부담 없이 1000건씩 나눠 지우는 정리 작업의 한 번이 `~/tune/u3.sql` 입니다. 작업은 이 문장을 지울 것이 없을 때까지 되풀이합니다.\n\n```sql\n{U3};\n```\n\n'
     '`EXPLAIN` 해 보면 한 번 지울 때마다 표 전체를 읽고 정렬합니다. `~/tune/u3.sql` 을 고치거나 인덱스를 만들어, 이 한 번이 **같은 1000건을 지우면서** '
     '실제로 읽은 행이 **5000 미만**이 되게 하세요. 채점은 트랜잭션 안에서 실행하고 되돌립니다. 직접 실행할 때도 `START TRANSACTION` 과 `ROLLBACK` 사이에서 하세요.',
     'LIMIT 이 있어도 "가장 오래된 1000건" 을 알려면 정렬된 순서로 읽을 수 있어야 합니다. created_at 순서로 읽는 길(인덱스)을 만들어 보세요.',
     "cd ~/tune\nmariadb shop -e \"EXPLAIN $(cat u3.sql)\"   # ALL, Using filesort\n"
     f"mariadb shop -e \"FLUSH STATUS; START TRANSACTION; $(cat u3.sql) ROLLBACK; {HANDLER}\" | tail -7   # 40만\n"
     "# 정렬 열에 인덱스\nmariadb shop -e \"CREATE INDEX ix_created ON access_log (created_at)\"\n"
     "# (id 가 시각 순서와 같으니 ORDER BY id 로 바꿔도 첫 번은 1000건에서 멈추지만, 지울 것이 1000건이 안 남은 마지막 번은 표 전체를 읽는다. 인덱스는 마지막 번까지 읽는 양이 일정하다)\n"
     f"mariadb shop -e \"FLUSH STATUS; START TRANSACTION; $(cat u3.sql) ROLLBACK; {HANDLER}\" | tail -7   # 1000여",
     SETUP(BASE3, dml_ref(U3, P3, 'u3')) + '; ' + put('/root/tune/u3.sql', U3 + ';\n'),
     [chk('같은 1000건을 지운다', dml_same('/root/tune/u3.sql', P3, 'u3')),
      chk('한 번에 실제로 읽은 행이 5000 미만이다', dml_reads_below('/root/tune/u3.sql', 5000))])

b.nt('매일 1년치를 다시 세는 집계',
     f'`shop.daily_stats` 는 날짜·상태별 주문 건수와 금액입니다. 어제 아침까지(12월 18일 분까지) 채워져 있고, 오늘 밤 배치 `~/tune/u4.sql` 은 해마다 길어지는 전체 기간을 다시 셉니다.\n\n```sql\n{U4};\n```\n\n'
     '주문은 들어온 뒤 날짜·상태·금액이 바뀌지 않아서 12월 18일까지의 집계는 이미 맞습니다. `~/tune/u4.sql` 을 고쳐, 실행한 뒤의 `daily_stats` 는 지금 배치와 **똑같으면서** '
     '실제로 읽은 행이 **20000 미만**이 되게 하세요. 채점은 트랜잭션 안에서 실행하고 되돌립니다. daily_stats 를 미리 채워 두면 안 됩니다.',
     '집계가 아직 없는 날의 주문만 읽으면 됩니다. orders 에 created_at 인덱스가 있습니다.',
     f"cd ~/tune\nmariadb shop -e \"FLUSH STATUS; START TRANSACTION; $(cat u4.sql) ROLLBACK; {HANDLER}\" | tail -7   # 100만\n"
     "mariadb shop -e \"SELECT MAX(day) FROM daily_stats\"   # 2026-12-18\n"
     "cat > u4.sql <<'EOF'\nINSERT INTO daily_stats\nSELECT DATE(created_at), status, COUNT(*), SUM(amount) FROM orders WHERE created_at >= '2026-12-19' GROUP BY 1, 2\n"
     "ON DUPLICATE KEY UPDATE cnt = VALUES(cnt), total = VALUES(total);\nEOF\n"
     f"mariadb shop -e \"FLUSH STATUS; START TRANSACTION; $(cat u4.sql) ROLLBACK; {HANDLER}\" | tail -7   # 3천 아래",
     SETUP(BASE4, dml_ref(U4, P4, 'u4')) + '; ' + put('/root/tune/u4.sql', U4 + ';\n'),
     [chk('실행한 뒤의 daily_stats 가 전체를 다시 센 것과 같다', ins_same('/root/tune/u4.sql', P4, 'u4')),
      chk('실제로 읽은 행이 20000 미만이다', ins_reads_below('/root/tune/u4.sql', 20000))])

b.choice('본문을 빼자 페이지가 줄었다',
         '문제 1 에서 본문 열을 빼자 같은 200행을 읽는데 페이지가 1200여 개에서 한 자리로 줄었습니다. 까닭으로 맞는 것은?',
         '본문 하나는 약 10KB, 페이지 하나는 16KB 입니다.',
         ['큰 본문은 행 밖 페이지에 따로 있어서, 고르지 않으면 그 페이지들을 읽지 않는다',
          '열 수가 줄면 옵티마이저가 PK 대신 더 작은 보조 인덱스를 골라 읽기 때문이다',
          'SELECT * 는 열 목록을 알아내려고 표의 모든 페이지를 한 번 훑고 나서 실행한다',
          '보낼 데이터가 줄어 네트워크 버퍼가 덜 차서, 서버가 페이지를 미리 읽지 않는다'],
         0,
         'DYNAMIC 행 형식에서 행이 페이지에 들어가기에 너무 크면 긴 TEXT 값은 행 밖(overflow) 페이지에 두고 행에는 20바이트짜리 위치만 남깁니다. '
         '200행의 본문을 내려면 행마다 행 밖 페이지 몇 개씩을 더 읽어야 했고, 본문을 고르지 않으면 행이 든 페이지 몇 개만 읽습니다. 두 쿼리 모두 PK 를 거꾸로 읽었고(보조 인덱스에는 title 이 없음), '
         'SELECT * 가 표를 미리 훑지도 않습니다. pages_accessed 는 서버 안의 페이지 접근이라 네트워크와 관계없습니다. ORM 의 기본 SELECT * 가 목록 화면에서 비싼 까닭입니다.')

b.fill('비어 있는 날만 다시 집계하기',
       '이미 있는 날짜·상태 줄은 새 값으로 덮고, 없는 줄은 새로 넣는 증분 집계를 완성하세요.',
       '키가 겹칠 때 할 일을 적는 절입니다. 넣으려던 값을 가리키는 함수가 있습니다.',
       "INSERT INTO daily_stats\nSELECT DATE(created_at), status, COUNT(*), SUM(amount) FROM orders WHERE created_at >= '2026-12-19' GROUP BY 1, 2\nON DUPLICATE KEY {0} cnt = {1}(cnt), total = {1}(total);",
       ['UPDATE', 'VALUES', 'REPLACE', 'SET'], [0, 1],
       '`ON DUPLICATE KEY UPDATE` 는 PK·UNIQUE 가 겹친 줄을 지우지 않고 그 자리에서 고치고, `VALUES(열)` 은 이번에 넣으려던 값을 가리킵니다(MariaDB 10.6 에서 쓰는 형태). '
       '`REPLACE` 는 겹친 줄을 지우고 새로 넣는 별도 문장이라 이 자리에 오지 못합니다. 읽는 범위를 아직 집계하지 않은 날로 줄이는 것이 핵심이고, '
       '주문이 나중에 바뀔 수 있는 표라면 바뀐 시각(updated_at)으로 범위를 잡아야 합니다.')

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import plain
plain(b, {
    1: '''mariadb shop -e "ANALYZE FORMAT=JSON $(cat ~/tune/q1.sql)" | grep -o '"pages_accessed": [0-9]*'   # 1200여

# * 대신 목록에 쓰는 다섯 열만 적는다
```edit /root/tune/q1.sql
-SELECT * FROM tickets WHERE status = 'O' ORDER BY id DESC LIMIT 200;
+SELECT id, cust_id, title, status, created_at FROM tickets WHERE status = 'O' ORDER BY id DESC LIMIT 200;
```

mariadb shop -e "ANALYZE FORMAT=JSON $(cat ~/tune/q1.sql)" | grep -o '"pages_accessed": [0-9]*'   # 한 자리''',
    2: '''mariadb shop -e "$(cat ~/tune/q2.sql) SHOW WARNINGS" | tail -2   # 1292 Truncated incorrect datetime value
mariadb shop -e "EXPLAIN $(cat ~/tune/q2.sql)"   # type index: 범위가 아니라 처음부터 훑는다

# MariaDB 10.6 은 끝의 +09:00 을 읽지 못한다. 떼고 "날짜 시각" 모양으로 적는다 (T 와 .000 은 있어도 읽는다)
```edit /root/tune/q2.sql
-SELECT id, cust_id, status, amount FROM orders WHERE created_at >= '2026-12-20T00:00:00.000+09:00' ORDER BY id;
+SELECT id, cust_id, status, amount FROM orders WHERE created_at >= '2026-12-20 00:00:00' ORDER BY id;
```

mariadb shop -e "FLUSH STATUS; $(cat ~/tune/q2.sql) SHOW SESSION STATUS LIKE 'Handler_read%';" | tail -7   # 10여''',
    4: '''mariadb shop -e "FLUSH STATUS; START TRANSACTION; $(cat ~/tune/u4.sql) ROLLBACK; SHOW SESSION STATUS LIKE 'Handler_read%';" | tail -7   # 100만
mariadb shop -e "SELECT MAX(day) FROM daily_stats"   # 2026-12-18

# 아직 집계하지 않은 12월 19일부터만 세게 WHERE 를 넣는다
```edit /root/tune/u4.sql
-INSERT INTO daily_stats SELECT DATE(created_at), status, COUNT(*), SUM(amount) FROM orders GROUP BY 1, 2 ON DUPLICATE KEY UPDATE cnt = VALUES(cnt), total = VALUES(total);
+INSERT INTO daily_stats
+SELECT DATE(created_at), status, COUNT(*), SUM(amount) FROM orders WHERE created_at >= '2026-12-19' GROUP BY 1, 2
+ON DUPLICATE KEY UPDATE cnt = VALUES(cnt), total = VALUES(total);
```

mariadb shop -e "FLUSH STATUS; START TRANSACTION; $(cat ~/tune/u4.sql) ROLLBACK; SHOW SESSION STATUS LIKE 'Handler_read%';" | tail -7   # 3천 아래''',
})

if __name__ == '__main__':
    preview(b)
