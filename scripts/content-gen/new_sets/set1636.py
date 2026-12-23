import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
from sqlt_lab import SETUP, SHOP, ANALYZED, REF, put, save_ref, same_result, one_select
# 세트 1636: 대용량 처리 실습 3 (SQL 튜닝 단원 176, 1625 뒤. 실습 비율 보강). docs/specs/spec_sql_tuning_category.md
# etude-linux-db(MariaDB 10.6.23, innodb_flush_log_at_trx_commit=1, 바이너리 로그 꺼짐)에서 잰 값(2026-12-18):
#  1 INSERT 2000건을 자동 커밋으로 → Innodb_os_log_fsyncs +2001 / 한 트랜잭션으로 → +2. 한도 50 (백그라운드 fsync 여유)
#  2 CSV 300줄을 줄마다 mariadb 를 새로 띄워 INSERT → Com_insert +300 / LOAD DATA INFILE 한 번 → Com_load +1, Com_insert +0
#  3 orders_old 에서 11월 전 주문(약 83%)을 지운 뒤 → data_length 2470만 그대로, .ibd 5450만 / OPTIMIZE TABLE(재생성) → data_length 473만, .ibd 840만
# 3 은 데이터베이스 분야 513 의 OPTIMIZE 실습과 같은 기능이지만, 여기서는 data_length·data_free 로 페이지가 비는 것을 보는 데 무게를 둔다.
# 채점은 실행 시간을 보지 않고 서버 카운터·결과·파일 크기만 본다. 1·2 는 채점이 표를 비우고 학습자 스크립트를 돌린 뒤 다시 비운다.

FSYNC = "mariadb -N -e \"SHOW GLOBAL STATUS LIKE 'Innodb_os_log_fsyncs'\" | cut -f2"
COM = "mariadb -N -e \"SHOW GLOBAL STATUS WHERE Variable_name IN ('Com_insert', 'Com_load')\" | cut -f2 | paste -sd' '"

# 2천 줄 파일은 setup 이 awk 로 만든다(명령이 너무 길어지지 않게). kind 는 'abcd'[i % 4]
LOAD1_GEN = ("seq 1 2000 | awk '{split(\"a b c d\", k, \" \"); printf \"INSERT INTO events_in (id, kind, v) VALUES (%d, \\x27%s\\x27, %d);\\n\", $1, k[$1 % 4 + 1], $1}' "
             "> /root/tune/load1.sql")
BASE1 = SHOP + "CREATE TABLE events_in (id INT PRIMARY KEY, kind CHAR(1) NOT NULL, v INT NOT NULL) ENGINE=InnoDB; "
OK1 = "[ \"$(mariadb -N shop -e 'SELECT CONCAT(COUNT(*), \":\", SUM(v), \":\", SUM(kind = \"a\")) FROM events_in')\" = '2000:2001000:500' ]"
# 서버 설정(innodb_flush_log_at_trx_commit)을 바꿔 fsync 를 줄이는 길은 막는다. 채점 뒤에는 1 로 되돌려 상태를 남기지 않는다
FLUSH1 = "[ \"$(mariadb -N -e 'SELECT @@GLOBAL.innodb_flush_log_at_trx_commit')\" = 1 ]"
RESTORE1 = "mariadb -e 'SET GLOBAL innodb_flush_log_at_trx_commit = 1'"
RUN1 = (f"mariadb shop -e 'TRUNCATE events_in'; f0=\"$({FSYNC})\"; timeout 60 mariadb shop < /root/tune/load1.sql >/dev/null 2>&1; r=$?; f1=\"$({FSYNC})\"; "
        f"{OK1}; ok=$?; {FLUSH1}; fl=$?; {RESTORE1}; mariadb shop -e 'TRUNCATE events_in'; [ $r -eq 0 ] && [ $ok -eq 0 ] && [ $fl -eq 0 ] && [ $((f1 - f0)) -lt 50 ]")
RUN1_DATA = (f"mariadb shop -e 'TRUNCATE events_in'; timeout 60 mariadb shop < /root/tune/load1.sql >/dev/null 2>&1; r=$?; {OK1}; ok=$?; "
             "mariadb shop -e 'TRUNCATE events_in'; [ $r -eq 0 ] && [ $ok -eq 0 ]")

CSV = "".join(f"{i},{['card', 'bank', 'cash'][i % 3]},{(i * 37) % 1000}\n" for i in range(1, 301))
CSV_SUM = sum((i * 37) % 1000 for i in range(1, 301))
LOAD2 = ("#!/bin/sh\n# 결제 CSV(id,method,amount)를 payments_in 에 넣는다\n"
         "while IFS=, read id method amount; do\n"
         "  mariadb shop -e \"INSERT INTO payments_in (id, method, amount) VALUES ($id, '$method', $amount)\"\n"
         "done < /root/tune/pay.csv\n")
BASE2 = SHOP + "CREATE TABLE payments_in (id INT PRIMARY KEY, method CHAR(4) NOT NULL, amount INT NOT NULL) ENGINE=InnoDB; "
OK2 = ("[ \"$(mariadb -N shop -e 'SELECT CONCAT(COUNT(*), \":\", SUM(amount), \":\", SUM(method = \"bank\")) FROM payments_in')\" = "
       f"'300:{CSV_SUM}:100' ]")
CSV_SAME = f"[ \"$(md5sum < /root/tune/pay.csv | cut -c1-32)\" = {__import__('hashlib').md5(CSV.encode()).hexdigest()} ]"
RUN2 = (f"mariadb shop -e 'TRUNCATE payments_in'; c0=\"$({COM})\"; timeout 60 sh /root/tune/load2.sh >/dev/null 2>&1; r=$?; c1=\"$({COM})\"; "
        f"{OK2}; ok=$?; mariadb shop -e 'TRUNCATE payments_in'; set -- $c0 $c1; "
        "[ $r -eq 0 ] && [ $ok -eq 0 ] && [ $(($3 - $1)) -eq 0 ] && [ $(($4 - $2)) -ge 1 ]")

BASE4 = SHOP + ("CREATE TABLE orders_old LIKE orders; INSERT INTO orders_old SELECT * FROM orders; DROP TABLE orders; "
                "DELETE FROM orders_old WHERE created_at < '2026-11-01'; " + ANALYZED('orders_old'))
OLD_ROWS = ("[ \"$(mariadb -N shop -e 'SELECT CONCAT(COUNT(*), \":\", MIN(created_at) >= \"2026-11-01\") FROM orders_old')\" = \"$(cat " + REF + "/old)\" ]")
SMALL = ("mariadb shop -e 'ANALYZE TABLE orders_old' >/dev/null && "
         "[ \"$(mariadb -N -e \"SELECT data_length < 10000000 FROM information_schema.tables WHERE table_schema='shop' AND table_name='orders_old'\")\" = 1 ] && "
         "[ \"$(stat -c %s /var/lib/mysql/shop/orders_old.ibd)\" -lt 20000000 ]")
HANDLER = "SHOW SESSION STATUS LIKE 'Handler_read%';"

b = SetBuilder(1636, '대용량 처리 실습 3: 행마다 커밋하는 적재, 줄마다 접속하는 CSV 적재, 지운 뒤 남은 공간',
               '대량 데이터를 넣고 지우는 작업 셋을 서버 카운터로 재서 고칩니다. 행마다 커밋해 로그를 2천 번 디스크에 쓰는 적재, CSV 한 줄마다 접속을 새로 여는 적재, '
               '대부분을 지웠는데도 파일 크기가 그대로인 표입니다.',
               'linux-db', 'SQL 튜닝', 176, 40, '🚚',
               [{"title": "LOAD DATA INFILE", "url": "https://mariadb.com/kb/en/load-data-infile/"},
                {"title": "innodb_flush_log_at_trx_commit", "url": "https://mariadb.com/kb/en/innodb-system-variables/#innodb_flush_log_at_trx_commit"},
                {"title": "OPTIMIZE TABLE", "url": "https://mariadb.com/kb/en/optimize-table/"}], 1636)
b.use_case = '대량 적재·이관·정리 배치가 오래 걸리거나 디스크를 많이 쓸 때'

b.nt('행마다 커밋하는 적재',
     '`~/tune/load1.sql` 은 `shop.events_in` 에 2천 건을 넣는 적재 파일입니다. INSERT 2천 줄이 그대로 들어 있습니다.\n\n'
     '```sql\nINSERT INTO events_in (id, kind, v) VALUES (1, \'b\', 1);\nINSERT INTO events_in (id, kind, v) VALUES (2, \'c\', 2);\n... (2000줄)\n```\n\n'
     '자동 커밋이라 INSERT 하나마다 커밋하고, 커밋마다 리두 로그를 디스크에 확정합니다(`innodb_flush_log_at_trx_commit=1`). 서버 상태 `Innodb_os_log_fsyncs` 가 얼마나 느는지 재 보세요.\n\n'
     '`~/tune/load1.sql` 을 고쳐서, 같은 2천 건을 넣으면서 `Innodb_os_log_fsyncs` 증가가 **50 미만**이 되게 하세요. 서버 설정은 바꾸지 않습니다.',
     '커밋할 때마다 디스크에 확정해야 하는 것은 그 트랜잭션의 로그입니다. 2천 건을 커밋 한 번으로 묶으면 확정도 한 번입니다.',
     "cd ~/tune\nmariadb shop -e 'TRUNCATE events_in'\nmariadb -N -e \"SHOW GLOBAL STATUS LIKE 'Innodb_os_log_fsyncs'\"   # 적재 전 값\n"
     "mariadb shop < load1.sql\nmariadb -N -e \"SHOW GLOBAL STATUS LIKE 'Innodb_os_log_fsyncs'\"   # 2천여 늘었다\n"
     "{ echo 'START TRANSACTION;'; cat load1.sql; echo 'COMMIT;'; } > load1.new && mv load1.new load1.sql\n"
     "mariadb shop -e 'TRUNCATE events_in'\nmariadb -N -e \"SHOW GLOBAL STATUS LIKE 'Innodb_os_log_fsyncs'\"\n"
     "mariadb shop < load1.sql\nmariadb -N -e \"SHOW GLOBAL STATUS LIKE 'Innodb_os_log_fsyncs'\"   # 몇 번만 늘었다\n"
     "# 아주 큰 적재는 몇천~몇만 건씩 나눠 커밋한다(한 트랜잭션이 너무 크면 언두와 복제 지연이 커진다)",
     SETUP(BASE1) + '; ' + LOAD1_GEN,
     [chk('load1.sql 이 2천 건을 그대로 넣는다', RUN1_DATA),
      chk('적재하는 동안 리두 로그 fsync 가 50번 미만이다', RUN1)])

b.nt('줄마다 접속하는 CSV 적재',
     '결제 CSV `~/tune/pay.csv` (300줄, `id,method,amount`) 를 `shop.payments_in` 에 넣는 `~/tune/load2.sh` 입니다.\n\n'
     f'```sh\n{LOAD2}```\n\n'
     '줄마다 mariadb 를 새로 띄워 접속하고 INSERT 를 보냅니다. 실제 파일은 수백만 줄입니다.\n\n'
     '`~/tune/load2.sh` 를 고쳐서, 서버가 **INSERT 문을 하나도 받지 않고**(`Com_insert` 증가 0) 파일을 **한 번에 적재**(`Com_load` 증가 1 이상)하게 하세요. 넣는 데이터(300건)는 같아야 하고 CSV 는 바꾸지 않습니다.',
     'MariaDB 에는 텍스트 파일을 한 문장으로 표에 넣는 명령이 있습니다. 줄마다 SQL 을 만들고 보내는 일이 없습니다. 열 구분자를 알려 주세요. 파일은 서버 프로세스(mysql 사용자)가 읽을 수 없는 /root 아래에 있으니, 클라이언트가 읽어 보내게 하는 키워드가 필요합니다.',
     "cd ~/tune\ncat > load2.sh <<'EOF'\n#!/bin/sh\nmariadb shop -e \"LOAD DATA LOCAL INFILE '/root/tune/pay.csv' INTO TABLE payments_in\n"
     "  FIELDS TERMINATED BY ',' (id, method, amount)\"\nEOF\n"
     "mariadb shop -e 'TRUNCATE payments_in'; sh load2.sh; mariadb shop -e 'SELECT COUNT(*), SUM(amount) FROM payments_in'\n"
     "# LOCAL 을 빼면 서버(mysql 사용자)가 파일을 직접 읽는데, /root 아래는 읽을 수 없어 Permission denied 가 난다",
     SETUP(BASE2) + '; ' + put('/root/tune/pay.csv', CSV) + '; ' + put('/root/tune/load2.sh', LOAD2),
     [chk('pay.csv 는 그대로다', CSV_SAME),
      chk('load2.sh 가 INSERT 없이 한 번의 적재로 300건을 넣는다', RUN2)])

b.nt('지웠는데 줄지 않는 파일',
     '`shop.orders_old` 는 주문 50만 건을 옮겨 둔 보관 표인데, 11월 전 주문(80% 남짓)을 DELETE 로 지웠습니다. 그런데 파일 `/var/lib/mysql/shop/orders_old.ibd` 크기도, `information_schema.tables` 의 `data_length` 도 그대로입니다.\n\n'
     '남은 행은 그대로 두고, `ANALYZE TABLE` 뒤 `data_length` 가 **1천만 바이트 미만**, `.ibd` 파일이 **2천만 바이트 미만**이 되게 하세요.',
     'DELETE 는 페이지 안의 행을 지우고 그 자리를 다음 INSERT 를 위해 남겨 둡니다. 페이지와 파일은 그대로입니다. 남은 행만으로 표를 다시 만들어야 페이지가 촘촘해지고 파일이 줄어듭니다.',
     "ls -l /var/lib/mysql/shop/orders_old.ibd   # 5천만 바이트 남짓\n"
     "mariadb shop -e \"SELECT data_length, data_free FROM information_schema.tables WHERE table_schema='shop' AND table_name='orders_old'\"\n"
     "mariadb shop -e 'OPTIMIZE TABLE orders_old'   # InnoDB 는 표를 새로 만들고(recreate) 통계를 모은다\n"
     "ls -l /var/lib/mysql/shop/orders_old.ibd   # 1천만 바이트 아래\n"
     "# ALTER TABLE orders_old FORCE 도 같다. 큰 표는 다시 만드는 동안 디스크가 두 배 필요하다. 지울 일이 잦은 표라면 파티션을 통째로 버리는 설계가 낫다",
     SETUP(BASE4, f"mariadb -N shop -e 'SELECT CONCAT(COUNT(*), \":\", MIN(created_at) >= \"2026-11-01\") FROM orders_old' > {REF}/old"),
     [chk('남은 주문은 그대로다', OLD_ROWS),
      chk('data_length 와 .ibd 파일이 줄었다', SMALL)])

b.choice('행마다 커밋이 느린 까닭',
         '문제 1 에서 자동 커밋으로 2천 건을 넣으면 리두 로그 fsync 가 2천 번 늘었습니다. 한 트랜잭션으로 묶으면 몇 번으로 줄어든 까닭으로 맞는 것은?',
         '커밋했다는 말은 서버가 꺼져도 그 변경이 남는다는 약속입니다. 그 약속을 지키려면 무엇이 디스크에 있어야 할까요?',
         ['커밋마다 그 트랜잭션의 리두 로그를 디스크에 확정해야 해서, 커밋 횟수만큼 fsync 한다',
          'INSERT 문마다 표의 데이터 페이지를 바로 디스크에 써야 해서, 문장 수만큼 fsync 한다',
          '트랜잭션으로 묶으면 리두 로그를 아예 쓰지 않고 메모리에만 두었다가 버리기 때문이다',
          '자동 커밋에서는 문장마다 통계를 다시 모으느라 매번 표 전체를 디스크에서 읽는다'],
         0,
         'innodb_flush_log_at_trx_commit=1 이면 커밋할 때마다 그 트랜잭션의 리두 로그를 디스크에 확정(fsync)해야 커밋이 끝납니다. 데이터 페이지는 나중에 천천히 씁니다. '
         '그래서 비용은 문장 수가 아니라 커밋 수를 따라갑니다. 한 트랜잭션으로 묶어도 리두 로그는 쓰지만 확정은 커밋 때 한 번입니다. '
         '설정을 2나 0으로 바꾸면 fsync 를 줄일 수 있지만 서버가 갑자기 꺼지면 마지막 1초 안팎의 커밋을 잃을 수 있어, 운영에서는 커밋을 묶는 쪽을 먼저 씁니다. Oracle 에서도 커밋마다 LGWR 이 로그를 쓰기를 기다리는 log file sync 대기가 같은 이야기입니다.')

b.fill('CSV 를 한 문장으로',
       '`/root/tune/pay.csv` (쉼표 구분) 를 payments_in 에 넣는 문장입니다. 빈칸을 채우세요.',
       '파일을 읽어 표에 넣는 명령과, 열 구분자를 정하는 절입니다.',
       "{0} DATA LOCAL INFILE '/root/tune/pay.csv' INTO TABLE payments_in FIELDS {1} BY ','",
       ['LOAD', 'TERMINATED', 'IMPORT', 'SEPARATED', 'COPY', 'DELIMITED'], [0, 1],
       '`LOAD DATA LOCAL INFILE ... FIELDS TERMINATED BY \',\'` 는 파일을 한 문장으로 넣습니다. 줄마다 SQL 을 만들고 접속하는 비용이 없고, 한 문장이라 커밋도 한 번입니다. '
       'LOCAL 은 클라이언트가 파일을 읽어 보내고, LOCAL 을 빼면 서버 프로세스가 자기 디스크에서 직접 읽습니다(그 파일을 읽을 권한과 secure_file_priv 설정이 필요합니다). COPY 는 PostgreSQL 의 같은 기능이고, Oracle 에서는 SQL*Loader 나 외부 표가 이 역할을 합니다.')

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import plain
plain(b, {
    1: '''# 고치기 전에 얼마나 느는지 잰다. 앞뒤 값의 차이가 2천쯤이다
mariadb -e "SHOW GLOBAL STATUS LIKE 'Innodb_os_log_fsyncs'"
mariadb shop < ~/tune/load1.sql
mariadb -e "SHOW GLOBAL STATUS LIKE 'Innodb_os_log_fsyncs'"

# 맨 앞에 START TRANSACTION, 맨 끝에 COMMIT 을 넣어 2천 건을 한 번에 커밋한다
sed -i '1i START TRANSACTION;' ~/tune/load1.sql
echo 'COMMIT;' >> ~/tune/load1.sql
head -2 ~/tune/load1.sql; tail -2 ~/tune/load1.sql

# 넣었던 것을 비우고 다시 잰다. 이번에는 몇 번만 는다
mariadb shop -e 'TRUNCATE events_in'
mariadb -e "SHOW GLOBAL STATUS LIKE 'Innodb_os_log_fsyncs'"
mariadb shop < ~/tune/load1.sql
mariadb -e "SHOW GLOBAL STATUS LIKE 'Innodb_os_log_fsyncs'"

# 아주 큰 적재는 몇천~몇만 건씩 나눠 커밋한다(한 트랜잭션이 너무 크면 언두와 복제 지연이 커진다)''',
    2: '''# 한 줄씩 읽는 반복문을 지우고 파일을 한 번에 넣는 LOAD DATA 로 바꾼다
```edit /root/tune/load2.sh
 #!/bin/sh
-# 결제 CSV(id,method,amount)를 payments_in 에 넣는다
-while IFS=, read id method amount; do
-  mariadb shop -e "INSERT INTO payments_in (id, method, amount) VALUES ($id, '$method', $amount)"
-done < /root/tune/pay.csv
+mariadb shop -e "LOAD DATA LOCAL INFILE '/root/tune/pay.csv' INTO TABLE payments_in
+  FIELDS TERMINATED BY ',' (id, method, amount)"
```

mariadb shop -e 'TRUNCATE payments_in'; sh ~/tune/load2.sh; mariadb shop -e 'SELECT COUNT(*), SUM(amount) FROM payments_in'

# LOCAL 을 빼면 서버(mysql 사용자)가 파일을 직접 읽는데, /root 아래는 읽을 수 없어 Permission denied 가 난다''',
})

if __name__ == '__main__':
    preview(b)
