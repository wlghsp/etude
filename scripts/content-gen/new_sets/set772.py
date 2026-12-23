import sys, os, base64; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 772: MariaDB 백업·복구 실습 2 (단원 74 "백업·복구와 복제" 의 두 번째 실습 짝). 방향(사용자 결정): SQL 을 쓰는 연습이 아니라, 사고 상황에서 "이 백업으로 정말 되살릴 수 있나, 무엇이 어긋났나"를
# 시스템의 실제 상태(백업 파일 머리말·binlog 파일 목록·복원한 사본·설정 파일)에서 읽고 판단하는 훈련이다. 단원 퀴즈: 59·91·109·414·415·508·514·562·634. 한 서버로 할 수 있는 일만 다룬다
# (mariadb-backup 은 이 이미지에 없다: command -v 로 확인).
# 비교한 세트(데이터베이스 분야 터미널·퀴즈 전체, 형제 세트 set64x~set768):
#  - 109(덤프 뜨기·gzip·삭제된 DB 복구·전체 덤프에서 표 하나(sed)·새 DB 에 복원해 행 수 검증), 91(복제 필드·dump 에서 복제 위치 찾기)
#  - 508(binlog 켜기·위치 읽기·실수 직전 위치·풀 백업 위치(master-data 머리말)·위치/시각으로 '실수 직전까지' 재생·binlog 가 둘로 나뉜 경우), 513(PURGE), 514(DROP 한 표 하나를 덤프에서 되살리기)
#  - 742(최소 권한 백업 계정·구조만 담은 로그 표·여러 DB 덤프에서 DB 하나 복원·지운 행 일부만 복원·문제 문장만 건너뛰기·ROW binlog 변경 전 값·실패한 밤의 백업(pipefail)·숨긴 비밀번호)
#  - 707(계정 이전·구조만 덤프·온전한 덤프 고르기), 727(DEFINER 없는 복원·max_allowed_packet 복원), 665(--where 부분 덤프·read_only 점검 창), 560(문자셋·시간대 개념), 634·415(퀴즈: 물리 백업·single-transaction 개념), 562·564(복제 구성)
# 이 세트의 새 각도 (각 도구·상황을 DB 에서 질의해 확인했다: skip-lock-tables / AUTO_INCREMENT 복원 후 / rewrite-db / start-datetime / skip-tz-utc / default-character-set / binlog_expire_logs_seconds 어디에도 없음):
#  1 --single-transaction 을 붙였는데도 복원본의 잔액과 이체 내역이 어긋난다: 표마다 따로 덤프하면 '한 시점'이 표마다 다르다 (109·415 는 옵션의 이유만 묻는 퀴즈, 일관성이 깨진 백업을 실습한 적 없음)
#  2 백업에서 되살린 표가 새 주문에 이미 나간 번호를 또 준다: 복원 뒤 자동 증가 번호를 다른 DB·협력사 파일의 흔적으로 정한다 (91 의 AUTO_INCREMENT 는 복제 서버 대역, 665 는 SMALLINT 확장)
#  3 위치가 적혀 있지 않은 백업(master-data 없이 뜸)에서 이어 복구: 백업이 끝난 시각과 binlog 이벤트 시각으로 시작점을 찾는다 (508 은 머리말의 위치를 읽는다)
#  4 백업은 있는데 이어 붙일 binlog 가 만료로 지워졌다: 머리말의 파일 이름과 서버의 binlog 목록을 견줘 알아채고, 새 풀 백업과 보관 기간(실행 중·재시작 뒤)을 바로잡는다 (513 은 PURGE 로 지우는 쪽)
#  5 행 수는 같은데 한글이 물음표로 저장된 백업: 행 수만 보는 복원 연습 스크립트를 내용까지 견주게 고친다 (109 는 행 수 검증, 560 은 접속 문자셋 개념)
#  6 백업 뒤에 만든 표를 DROP: 백업에 없는 표를 binlog 만으로 되살린다 — 운영 DB 에 재생하면 다른 표가 두 번 적용되므로 DB 이름을 바꿔 임시 DB 에서 재생 (508·742 는 백업에 있는 표)
#  7 옛 서버(+09:00)에서 --skip-tz-utc 로 뜬 덤프를 UTC 서버에 복원하니 TIMESTAMP 만 9시간 어긋난다 (560 은 시간대 개념, 복원 사고는 처음)
# 객관식(복원할 때 외래 키 순서가 문제 되지 않는 이유와 남는 위험), 빈칸(binlog 를 이름 앞까지 지우는 PURGE), 순서(백업에 없는 표를 임시 DB 로 되살리는 순서)

def put(path, text):
    return f"echo {base64.b64encode(text.encode()).decode()} | base64 -d > {path}"

STOP = "mariadb-admin shutdown >/dev/null 2>&1; for i in $(seq 1 30); do mariadb-admin ping >/dev/null 2>&1 || break; sleep 0.5; done"
def BINUP(retention=False):
    ret = ("printf '[mysqld]\\nexpire_logs_days=1\\n' > /etc/mysql/mariadb.conf.d/70-retention.cnf; " if retention else "")
    return STOP + "; printf '[mysqld]\\nlog_bin=/var/lib/mysql/mysql-bin\\nserver_id=1\\n' > /etc/mysql/mariadb.conf.d/99-binlog.cnf; " + ret + DBUP
DIRS = "rm -rf /srv/backup; mkdir -p /srv/backup"
def sqlrun(sql):
    """긴 SQL 을 파일로 풀어 한 번에 실행하고 지운다 (verify 는 LANG 이 없어서 문자셋을 명시한다)"""
    return put('/srv/.lab_setup.sql', sql) + "; mariadb --default-character-set=utf8mb4 < /srv/.lab_setup.sql; rm -f /srv/.lab_setup.sql"
def sqlv(r): return '(' + ','.join('NULL' if v is None else (str(v) if isinstance(v, int) else "'" + v + "'") for v in r) + ')'
def ins(t, rows, cols=''): return f"INSERT INTO {t} {cols} VALUES " + ','.join(sqlv(r) for r in rows) + ";"
def eqrows(label, db_table, expr, expected, where='1', order='id'):
    """표(의 일부 행)의 내용을 한 줄 문자열로 만들어 기대값과 견준다"""
    return chk(label, f"[ \"$(mariadb -N --default-character-set=utf8mb4 -e \"SELECT GROUP_CONCAT({expr} ORDER BY {order} SEPARATOR ';') FROM {db_table} WHERE {where}\" 2>/dev/null)\" = '{expected}' ]")

# 채점용 복원: 학습자가 만든 덤프를 '이 임시 DB 에만 권한이 있는 계정'으로, DB 만들기·지우기·USE 줄을 걸러 낸 뒤 푼다 (덤프 안의 DROP DATABASE 같은 문장이 운영 DB 에 닿지 못하게)
RSF = ("rs() { mariadb -e \"DROP DATABASE IF EXISTS $2; CREATE DATABASE $2; DROP USER IF EXISTS 'chk772'@'localhost'; CREATE USER 'chk772'@'localhost' IDENTIFIED BY 'Ck-772x'; "
       "GRANT ALL ON $2.* TO 'chk772'@'localhost'; GRANT USAGE ON *.* TO 'chk772'@'localhost' WITH MAX_STATEMENT_TIME 5\" >/dev/null 2>&1 || return 1; "
       "grep -v -i -E '^(/\\*![0-9]+ )?(CREATE|DROP) DATABASE|^USE |^[[:space:]]*(\\\\|system[[:space:]]|source[[:space:]]|![[:space:]]|\\.[[:space:]])|;[[:space:]]*\\\\[!.a-z]' \"$1\" > /srv/.rs772.sql 2>/dev/null; chmod 644 /srv/.rs772.sql; "
       "MYSQL_PWD='Ck-772x' timeout 6 setpriv --reuid=nobody --regid=nogroup --clear-groups mariadb --force --default-character-set=utf8mb4 -uchk772 \"$2\" < /srv/.rs772.sql >/dev/null 2>&1; rm -f /srv/.rs772.sql; }; "
       "rsend() { mariadb -e \"DROP DATABASE IF EXISTS $1; DROP USER IF EXISTS 'chk772'@'localhost'\" >/dev/null 2>&1; }; ")

b = SetBuilder(772, 'MariaDB 백업·복구 실습 2: 어긋난 백업 알아채기, 번호 겹침, 위치 없는 백업, 끊긴 binlog, 한글, 백업에 없는 표, 시각',
               '백업은 파일이 있다고 끝나지 않습니다. 복원해 보면 잔액과 이체 내역이 안 맞는 백업, 복원 뒤 새 주문이 이미 나간 번호를 또 받는 표, 위치가 적히지 않은 백업에 binlog 를 이어 붙이기, 이어 붙일 binlog 가 만료로 지워진 백업 체계, 행 수는 맞는데 한글이 물음표가 된 백업, 백업 뒤에 만든 표를 DROP 한 사고, 옛 서버의 시각이 9시간 어긋난 복원을 직접 겪으며 무엇이 어긋났는지 서버의 실제 상태에서 읽고 바로잡습니다.',
               'linux-db', '데이터베이스', 74, 90, '🧯',
               [{"title": "mariadb-dump", "url": "https://mariadb.com/kb/en/mariadb-dump/"}, {"title": "mariadb-binlog", "url": "https://mariadb.com/kb/en/mariadb-binlog/"},
                {"title": "PURGE BINARY LOGS", "url": "https://mariadb.com/kb/en/purge-binary-logs/"}, {"title": "옵션 파일", "url": "https://mariadb.com/kb/en/configuring-mariadb-with-option-files/"}], 772)

# ---------------------------------------------------------------- 1 표마다 따로 뜬 덤프
T1_SQL = ("DROP DATABASE IF EXISTS bank; CREATE DATABASE bank; USE bank; "
          "CREATE TABLE accounts (id INT PRIMARY KEY, balance INT NOT NULL) ENGINE=InnoDB; INSERT INTO accounts VALUES (1,1000),(2,1000); "
          "CREATE TABLE ledger (id INT AUTO_INCREMENT PRIMARY KEY, amt INT NOT NULL) ENGINE=InnoDB; "
          "CREATE TABLE audit_log (id INT PRIMARY KEY, msg VARCHAR(40)) ENGINE=InnoDB; "
          "INSERT INTO audit_log SELECT seq, CONCAT('event-', seq, '-xxxxxxxxxxxxxxxx') FROM seq_1_to_300000;\n"
          "DELIMITER ;;\n"
          "CREATE PROCEDURE run_writer() BEGIN WHILE 1 DO START TRANSACTION; UPDATE accounts SET balance = balance - 10 WHERE id = 1; INSERT INTO ledger (amt) VALUES (10); "
          "UPDATE accounts SET balance = balance + 10 WHERE id = 2; COMMIT; DO SLEEP(0.02); END WHILE; END;;\n"
          "DELIMITER ;\n")
T1_SH = """#!/bin/sh
# 밤 백업: 표를 하나씩 덤프해서 한 파일로 모은다. 서버에 부담을 덜 주려고 표 사이에 잠깐 쉰다.
OUT=/srv/backup/nightly.sql
: > "$OUT.part"
for t in accounts audit_log ledger; do
  mariadb-dump --single-transaction bank "$t" >> "$OUT.part"
  sleep 1
done
mv "$OUT.part" "$OUT"
"""
T1_SETUP = (DBUP + "; " + DIRS + "; mkdir -p /srv/lab; " + sqlrun(T1_SQL) + "; setsid mariadb bank -e 'CALL run_writer()' </dev/null >/dev/null 2>&1 & "
            "sleep 1; " + put('/srv/backup/nightly.sh', T1_SH) + "; sh /srv/backup/nightly.sh; " + CLEAN)
T1_COUNT = "mariadb -N -e 'SELECT COUNT(*) FROM bank.ledger'"
b.nt('복원해 보니 잔액과 이체 내역이 서로 맞지 않는 백업',
     '`bank` 데이터베이스에는 잔액 표 `accounts`, 이체 내역 표 `ledger`, 큰 로그 표 `audit_log` 가 있고, 앱이 **지금도 계속** 이체를 처리하고 있습니다. 한 번의 이체는 `accounts` 의 잔액 두 개를 바꾸면서 `ledger` 에 한 줄을 남기는 트랜잭션 하나입니다. 그래서 어느 한 순간을 잘라 보면 `accounts` 1번 잔액과 `ledger` 의 금액 합계를 더한 값은 늘 같아야 합니다.\n\n'
     '밤 백업 스크립트 `/srv/backup/nightly.sh` 는 `--single-transaction` 까지 붙여서 `/srv/backup/nightly.sql` 을 만드는데, 이 파일을 다른 DB 에 복원해 보니 위 관계가 깨져 있습니다. (직접 새 DB 에 풀어서 확인해 보세요. 운영 `bank` 에는 풀지 마세요.)\n\n'
     '스크립트를 고쳐서, **앱을 멈추지 않고**(이체 작업은 계속 돌아야 합니다) 실행할 때마다 한 시점의 모습이 담긴 백업이 `/srv/backup/nightly.sql` 로 나오게 하세요. 세 표와 자료가 모두 들어 있어야 합니다.',
     '스크립트가 만든 백업이 어느 시점의 모습인지, 그 시점이 어디서 정해지는지 생각해 보세요.',
     "cat > /srv/backup/nightly.sh <<'EOF'\n#!/bin/sh\nmariadb-dump --single-transaction bank > /srv/backup/nightly.sql\nEOF\nsh /srv/backup/nightly.sh\n"
     "mariadb -e 'DROP DATABASE IF EXISTS bank_chk; CREATE DATABASE bank_chk' && mariadb bank_chk < /srv/backup/nightly.sql\n"
     "mariadb -N -e 'SELECT (SELECT balance FROM bank_chk.accounts WHERE id=1) + (SELECT SUM(amt) FROM bank_chk.ledger)'\nmariadb -e 'DROP DATABASE bank_chk'\n\n"
     "# --single-transaction 은 mariadb-dump 한 번을 실행하는 동안의 한 시점을 보장한다. 표마다 따로 부르면 표마다 시점이 달라서, accounts 를 뜬 뒤 ledger 를 뜨는 사이에 커밋된 이체가 ledger 에만 담긴다.\n"
     "# 표 이름을 한 번에 나열하거나 데이터베이스 이름만 주면 한 시점으로 뜬다 (--lock-all-tables 도 일관되지만 FLUSH TABLES WITH READ LOCK 으로 덤프하는 동안 쓰기를 막는다)",
     T1_SETUP,
     [chk('앱의 이체 작업이 멈추지 않고 계속 돈다', f"c1=$({T1_COUNT}); sleep 0.4; c2=$({T1_COUNT}); [ \"$c2\" -gt \"$c1\" ]"),
      chk('고친 스크립트로 뜬 백업을 복원하면 세 표가 모두 있고 잔액과 이체 내역이 서로 맞는다',
          RSF + "rm -f /srv/backup/nightly.sql; timeout 8 sh /srv/backup/nightly.sh >/dev/null 2>&1; [ -s /srv/backup/nightly.sql ] || exit 1; rs /srv/backup/nightly.sql chk772a; "
          "r=$(mariadb -N -e \"SELECT (SELECT COUNT(*) FROM information_schema.tables WHERE table_schema='chk772a' AND table_name IN ('accounts','ledger','audit_log')), "
          "(SELECT COUNT(*) FROM chk772a.audit_log), (SELECT balance FROM chk772a.accounts WHERE id=1) + (SELECT COALESCE(SUM(amt),0) FROM chk772a.ledger), "
          "(SELECT balance FROM chk772a.accounts WHERE id=2) - (SELECT COALESCE(SUM(amt),0) FROM chk772a.ledger)\" 2>/dev/null | tr '\\t' ','); rsend chk772a; [ \"$r\" = '3,300000,1000,1000' ]")])

# ---------------------------------------------------------------- 2 복원한 표의 새 번호
T2_SQL = ("DROP DATABASE IF EXISTS shop; CREATE DATABASE shop; USE shop; "
          "CREATE TABLE orders (id INT AUTO_INCREMENT PRIMARY KEY, customer VARCHAR(10) NOT NULL, amount INT NOT NULL) ENGINE=InnoDB; "
          "INSERT INTO orders (customer, amount) SELECT CONCAT('c', seq MOD 7), 1000 + seq * 10 FROM seq_1_to_60; "
          "DROP DATABASE IF EXISTS billing; CREATE DATABASE billing; USE billing; "
          "CREATE TABLE invoices (id INT AUTO_INCREMENT PRIMARY KEY, order_id INT NOT NULL, total INT NOT NULL) ENGINE=InnoDB; "
          "INSERT INTO invoices (order_id, total) SELECT seq, 1000 + seq * 10 FROM seq_1_to_71 WHERE seq >= 50;")
T2_CSV = "order_id,carrier,shipped_at\n64,CJ,2026-11-25\n71,HJ,2026-11-25\n58,CJ,2026-11-24\n73,LT,2026-11-26\n66,HJ,2026-11-25\n69,CJ,2026-11-26\n72,LT,2026-11-26\n60,HJ,2026-11-24\n"
import hashlib
T2_MD5 = hashlib.md5(T2_CSV.encode()).hexdigest()
T2_AI = "mariadb -N -e \"SELECT AUTO_INCREMENT FROM information_schema.TABLES WHERE table_schema='shop' AND table_name='orders'\""
b.nt('복원한 주문 표에서 새 주문이 이미 나간 번호와 겹친다',
     '`shop.orders` 는 어젯밤 백업으로 복원했고, 오늘 들어온 주문 몇 건은 되살릴 수 없는 것으로 정리됐습니다. 그런데 복원 직후 앱이 새 주문을 받기 시작하면, 그 주문 번호가 **이미 다른 곳에서 쓰인 번호와 겹칠** 수 있습니다. 사라진 주문의 번호는 다른 곳에 남아 있습니다 (`billing` 데이터베이스와 협력사가 보내 준 `/srv/partner/` 아래 파일을 살펴보세요).\n\n'
     '앞으로 들어올 주문이 **어디에서든 이미 쓰인 번호와 겹치지 않게** 하세요. 지금 있는 주문 행은 바꾸거나 빈 행으로 채워 넣지 말고, 다른 표와 파일도 그대로 둡니다. (새 주문을 직접 넣어 보지는 마세요.)',
     '표가 "다음에 줄 번호"를 어디에 기억하는지, 그 값을 바꿀 수 있는지 생각해 보세요. 외부 기록의 번호는 한곳에 모여 있지 않으니 모두 확인하세요.',
     "mariadb -N -e 'SELECT MAX(order_id) FROM billing.invoices'     # 71\ncut -d, -f1 /srv/partner/shipments.csv | sort -n | tail -1     # 73 (마지막 줄이 아니라 가장 큰 값)\n"
     "mariadb -e 'ALTER TABLE shop.orders AUTO_INCREMENT = 74'\n\n# 복원한 표는 백업에 담긴 '다음 번호'(AUTO_INCREMENT)를 그대로 가진다. 사라진 주문이 이미 외부(청구·협력사)에 나간 번호를 쓰고 있었으므로, 모든 기록 중 가장 큰 번호보다 크게 올려 둔다",
     DBUP + "; rm -rf /srv/partner; mkdir -p /srv/partner; " + sqlrun(T2_SQL) + "; " + put('/srv/partner/shipments.csv', T2_CSV) + "; " + CLEAN,
     [chk('다음에 줄 주문 번호가 이미 쓰인 어떤 번호보다 크다',
          f"M1=$(mariadb -N -e 'SELECT MAX(order_id) FROM billing.invoices'); M2=$(awk -F, 'NR>1 && $1+0>m {{m=$1+0}} END{{print m+0}}' /srv/partner/shipments.csv); "
          f"M=$(( M1 > M2 ? M1 : M2 )); A=$({T2_AI}); [ \"$A\" -gt \"$M\" ] && [ \"$A\" -le 2000000000 ]"),
      chk('있던 주문 행은 하나도 바뀌지 않았다', "[ \"$(mariadb -N -e 'SELECT CONCAT(COUNT(*),\",\",MAX(id),\",\",SUM(amount)) FROM shop.orders')\" = '60,60,78300' ]"),
      chk('청구 표와 협력사 파일은 그대로다', f"[ \"$(mariadb -N -e 'SELECT CONCAT(COUNT(*),\",\",MAX(order_id)) FROM billing.invoices')\" = '22,71' ] && [ \"$(md5sum < /srv/partner/shipments.csv | cut -d' ' -f1)\" = {T2_MD5} ]")])

# ---------------------------------------------------------------- 3 위치가 없는 백업
T3_SQL1 = ("DROP DATABASE IF EXISTS shop; CREATE DATABASE shop; USE shop; CREATE TABLE items (id INT AUTO_INCREMENT PRIMARY KEY, name VARCHAR(30) NOT NULL, price INT NOT NULL, qty INT NOT NULL) ENGINE=InnoDB; "
           + ins('items', [(1, 'apple', 1000, 10), (2, 'pear', 2000, 20), (3, 'grape', 3000, 30), (4, 'peach', 4000, 40), (5, 'plum', 5000, 50)]) + " RESET MASTER;")
T3_PRE = ["INSERT INTO items VALUES (6,'melon',3500,15)", "UPDATE items SET qty=qty+10 WHERE id=1"]
T3_POST = ["INSERT INTO items VALUES (7,'kiwi',2500,8)", "UPDATE items SET qty=qty+5 WHERE id=2", "UPDATE items SET price=price+100 WHERE id=3"]
def runs(steps): return "; ".join(f"mariadb shop -e \"{s}\"" for s in steps)
T3_SETUP = (BINUP() + "; " + DIRS + "; " + sqlrun(T3_SQL1) + "; " + runs(T3_PRE) + "; sleep 2; mariadb-dump --single-transaction shop > /srv/backup/nightly.sql; sleep 2; " +
            runs(T3_POST) + "; sleep 1; mariadb shop -e 'UPDATE items SET price = 0'; " + CLEAN)
T3_EXPECT = '1:apple:1000:20;2:pear:2000:25;3:grape:3100:30;4:peach:4000:40;5:plum:5000:50;6:melon:3500:15;7:kiwi:2500:8'
b.nt('위치가 적혀 있지 않은 백업에서 실수 직전까지 되돌리기',
     '`shop.items` 에서 누군가 **WHERE 없는 `UPDATE items SET price = 0`** 을 실행해 모든 상품 가격이 0 이 됐습니다. 이 서버는 binlog 가 켜져 있고(`/var/lib/mysql/mysql-bin.000001`), 어젯밤 풀 백업 `/srv/backup/nightly.sql` 이 있습니다.\n\n'
     '그런데 이 백업은 `--master-data` 없이 떠서 **binlog 위치가 적혀 있지 않습니다.** 백업 뒤에 들어온 정상 변경(새 상품 추가, 재고 가산, 가격 인상)은 binlog 에만 있습니다. 백업을 복원하고, binlog 에서 **백업 이후부터 실수 직전까지만** 이어 재생해 `shop.items` 를 실수 직전 상태로 되돌리세요. (처음부터 재생하면 백업에 이미 담긴 변경이 두 번 적용됩니다.)',
     '위치가 없어도 시작점을 알 방법이 있습니다. 백업 파일 어딘가에 백업이 끝난 때가 남아 있고, binlog 의 이벤트에도 각자의 시각이 있습니다.',
     "grep 'Dump completed' /srv/backup/nightly.sql     # -- Dump completed on 2026-11-26 15:20:03\n"
     "F=/var/lib/mysql/mysql-bin.000001\nmariadb-binlog $F | grep -n 'price = 0\\|^# at\\|^#26' | tail -20     # 실수 문장의 위치를 찾는다\n"
     "T=$(grep 'Dump completed' /srv/backup/nightly.sql | sed 's/.*on //')\n"
     "BAD=$(mariadb-binlog $F | awk '/^# at /{p=$3} /GTID [0-9]/{g=p} /price = 0/{print g}')\n"
     "mariadb shop < /srv/backup/nightly.sql\nmariadb-binlog --start-datetime=\"$T\" --stop-position=$BAD $F | mariadb\nmariadb -N shop -e 'SELECT * FROM items'\n\n"
     "# 백업이 끝난 시각 이후의 이벤트만 재생하면 백업에 이미 들어 있던 변경은 건너뛴다. 끝은 실수 문장이 시작하는 위치로 막는다. (시각은 초 단위라서 백업과 같은 초에 일어난 변경이 있으면 위치로 정하는 편이 정확하다. binlog 에서 읽은 문장을 손으로 다시 입력해도 값은 같아지지만, 빠뜨리거나 순서를 틀리기 쉬워 재생을 쓴다)",
     T3_SETUP,
     [eqrows('items 가 실수 직전 상태가 됐다 (백업에 담긴 변경도, 백업 뒤의 정상 변경도 한 번씩만)', 'shop.items', "CONCAT(id,':',name,':',price,':',qty)", T3_EXPECT)])

# ---------------------------------------------------------------- 4 이어 붙일 binlog 가 없다
T4_SQL1 = ("DROP DATABASE IF EXISTS shop; CREATE DATABASE shop; USE shop; CREATE TABLE orders (id INT AUTO_INCREMENT PRIMARY KEY, item VARCHAR(20) NOT NULL, qty INT NOT NULL) ENGINE=InnoDB; "
           + ins('orders', [(1, 'pen', 10), (2, 'cup', 20), (3, 'ink', 30)]) + " RESET MASTER;")
T4_SETUP = (BINUP(retention=True) + "; " + DIRS + "; " + sqlrun(T4_SQL1) + "; mariadb -e 'FLUSH BINARY LOGS'; mariadb-dump --single-transaction --master-data=2 shop > /srv/backup/weekly.sql; "
            "mariadb shop -e \"INSERT INTO orders VALUES (4,'pad',40)\"; mariadb -e 'FLUSH BINARY LOGS'; mariadb shop -e \"INSERT INTO orders VALUES (5,'tape',7)\"; mariadb -e 'FLUSH BINARY LOGS'; "
            "mariadb shop -e \"UPDATE orders SET qty=qty+1 WHERE id=1\"; mariadb -e 'FLUSH BINARY LOGS'; mariadb shop -e \"INSERT INTO orders VALUES (6,'clip',2)\"; mariadb -e 'FLUSH BINARY LOGS'; "
            "mariadb shop -e \"INSERT INTO orders VALUES (7,'glue',9)\"; mariadb -e \"PURGE BINARY LOGS TO 'mysql-bin.000005'\"; "
            + put('/srv/backup/schedule.txt', "풀 백업: 매주 일요일 새벽 2시, 이 서버에서 /srv/backup/weekly.sql 로 저장한다 (--single-transaction --master-data=2).\n") + "; " + CLEAN)
T4_SECS = ("mariadbd --print-defaults 2>/dev/null | tr ' ' '\\n' | grep -E '^--(expire[-_]logs[-_]days|binlog[-_]expire[-_]logs[-_]seconds)=' | tail -1 | "
           "awk -F= '{ if ($1 ~ /days/) print $2 * 86400; else print $2 + 0 }'")
T4_HDR = "grep -o \"MASTER_LOG_FILE='[^']*'\" /srv/backup/fresh.sql | head -1 | cut -d\"'\" -f2"
b.nt('백업은 있는데 이어 붙일 binlog 가 남아 있지 않다',
     '`/srv/backup/weekly.sql` 은 일요일 새벽에 뜬 풀 백업(`--master-data=2`)이고, 사고가 나면 이 백업에 binlog 를 이어 재생해 사고 직전으로 되돌린다는 것이 복구 계획입니다. 백업은 매주 일요일 새벽에 한 번 뜹니다(`/srv/backup/schedule.txt`). 그런데 오늘 복구 연습을 해 보려니 **이 계획이 실제로는 동작하지 않는다**는 것을 알았습니다.\n\n'
     '원인을 찾아 두 가지를 하세요.\n1. 지금 시점에서 다시 이어 붙일 수 있는 풀 백업을 `/srv/backup/fresh.sql` 로 새로 뜹니다. (`--master-data=2` 로 위치도 남기고, 운영 중이니 `--single-transaction` 으로 뜹니다.)\n'
     '2. 같은 일이 되풀이되지 않게 서버의 binlog **보관 기간**을 바로잡습니다. 일요일 백업이 하루쯤 실패해도 이어 붙일 수 있어야 하고, 디스크 때문에 무기한 보관은 안 됩니다. **지금 돌고 있는 서버에 적용**하고, **재시작 뒤에도 유지**되게 하세요.',
     '백업 파일 맨 위에 적힌 binlog 파일 이름과 서버에 지금 남아 있는 binlog 목록을 견줘 보세요. 보관 기간 설정이 여러 설정 파일에 있으면 어느 쪽이 이기는지도 확인하세요.',
     "grep 'MASTER_LOG_FILE' /srv/backup/weekly.sql      # mysql-bin.000002\nmariadb -e 'SHOW BINARY LOGS'                       # 000005 부터 있다 → 이어 붙일 수 없다\ngrep -rn expire /etc/mysql/                         # 50-server.cnf 는 10 일, 70-retention.cnf 는 1 일 (나중 파일이 이긴다)\n\n"
     "mariadb-dump --single-transaction --master-data=2 shop > /srv/backup/fresh.sql\n"
     "sed -i 's/^expire_logs_days=.*/expire_logs_days=10/' /etc/mysql/mariadb.conf.d/70-retention.cnf\nmariadb -e 'SET GLOBAL expire_logs_days=10'\n\n"
     "# 백업이 가리키는 binlog(000002)는 만료로 이미 지워졌다. 이 백업만으로는 백업 뒤의 변경을 이어 붙일 수 없으므로 새 풀 백업을 뜬다. 보관 기간(1일)은 백업 주기(7일)보다 짧으면 안 된다. 50-server.cnf 를 고쳐도 나중에 읽히는 70-retention.cnf 가 이긴다",
     T4_SETUP,
     [chk('새 풀 백업이 끝까지 쓰였고 위치가 적혀 있다', "tail -n 3 /srv/backup/fresh.sql 2>/dev/null | grep -q 'Dump completed' && grep -q \"MASTER_LOG_FILE='mysql-bin\\.[0-9]*', MASTER_LOG_POS=[0-9]*\" /srv/backup/fresh.sql"),
      chk('새 백업이 가리키는 binlog 파일이 지금 서버에 남아 있다', f"f=$({T4_HDR}); [ -n \"$f\" ] && mariadb -N -e 'SHOW BINARY LOGS' | cut -f1 | grep -qx \"$f\""),
      chk('새 백업은 지금 데이터를 담고 있다', RSF + "rs /srv/backup/fresh.sql chk772b; a=$(mariadb -N -e \"SELECT MD5(GROUP_CONCAT(id,item,qty ORDER BY id)) FROM chk772b.orders\" 2>/dev/null); "
          "b=$(mariadb -N -e \"SELECT MD5(GROUP_CONCAT(id,item,qty ORDER BY id)) FROM shop.orders\"); rsend chk772b; [ -n \"$a\" ] && [ \"$a\" = \"$b\" ]"),
      chk('지금 돌고 있는 서버의 binlog 보관 기간이 백업 주기에 맞다', "s=$(mariadb -N -e 'SELECT @@binlog_expire_logs_seconds'); [ \"$s\" -ge 691200 ] && [ \"$s\" -le 2592000 ]"),
      chk('재시작해도 같은 보관 기간이 적용된다', f"s=$({T4_SECS}); [ -n \"$s\" ] && [ \"$s\" -ge 691200 ] && [ \"$s\" -le 2592000 ]")])

# ---------------------------------------------------------------- 5 한글이 물음표가 된 백업
NAMES = [a + b_ for a, b_ in zip(['김', '이', '박', '최', '정', '강', '조', '윤', '장', '임'] * 3, ['민수', '서연', '지훈', '하윤', '도현', '수아', '준서', '지우', '현우', '예은', '시우', '서윤', '건우', '채원', '유준',
                                                                                              '다은', '민재', '소율', '은우', '지안', '태민', '나연', '승현', '가은', '재원', '보람', '동현', '아린', '성민', '유진'])]
CITIES = ['서울', '부산', '대구', '인천', '광주', '대전']
T5_SQL = ("DROP DATABASE IF EXISTS crm; CREATE DATABASE crm CHARACTER SET utf8mb4; USE crm; "
          "CREATE TABLE customers (id INT PRIMARY KEY, name VARCHAR(30) NOT NULL, city VARCHAR(20) NOT NULL) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4; "
          + ins('customers', [(i + 1, n, CITIES[i % 6]) for i, n in enumerate(NAMES)]))
T5_NIGHTLY = """#!/bin/sh
# 밤마다 crm 을 덤프한다 (옛 서버에서 쓰던 스크립트를 그대로 옮겨 왔다)
mariadb-dump --single-transaction --default-character-set=latin1 crm > /srv/backup/nightly.sql
"""
T5_VERIFY = """#!/bin/sh
# 사용법: sh /srv/backup/verify.sh 덤프파일
# 덤프를 임시 DB(crm_verify)에 풀어서 운영 DB 와 견준다. 같으면 OK, 아니면 FAIL 을 출력하고 종료 코드 1 로 끝난다.
F="$1"
mariadb -e 'DROP DATABASE IF EXISTS crm_verify; CREATE DATABASE crm_verify'
if ! mariadb crm_verify < "$F"; then
  echo "FAIL: 복원 실패"; mariadb -e 'DROP DATABASE IF EXISTS crm_verify'; exit 1
fi
A=$(mariadb -N -e 'SELECT COUNT(*) FROM crm.customers')
B=$(mariadb -N -e 'SELECT COUNT(*) FROM crm_verify.customers')
mariadb -e 'DROP DATABASE IF EXISTS crm_verify'
if [ "$A" = "$B" ]; then echo "OK ($B rows)"; else echo "FAIL: 행 수가 다르다 ($A / $B)"; exit 1; fi
"""
T5_SETUP = (DBUP + "; " + DIRS + "; " + sqlrun(T5_SQL) + "; " + put('/srv/backup/nightly.sh', T5_NIGHTLY) + "; " + put('/srv/backup/verify.sh', T5_VERIFY) + "; sh /srv/backup/nightly.sh; " + CLEAN)
LOC = 'export LANG=C.UTF-8 LC_ALL=C.UTF-8; '
T5_NAMES_MD5 = "SELECT MD5(GROUP_CONCAT(name, city ORDER BY id))"
b.nt('행 수는 맞는데 한글이 물음표가 된 백업',
     '`crm.customers` 의 고객 이름과 도시는 한글인데, 밤 백업 `/srv/backup/nightly.sql` 을 열어 보면 **글자가 물음표로 바뀌어** 있습니다. 그런데 복원 연습 스크립트 `/srv/backup/verify.sh` 는 이 백업도 `OK` 라고 합니다. (`sh /srv/backup/verify.sh 덤프파일` 은 덤프를 임시 DB 에 풀어 운영 DB 와 견준 뒤 `OK` 또는 `FAIL`(종료 코드 1)을 냅니다. 먼저 돌려 보세요.)\n\n'
     '1. `nightly.sh` 를 고쳐서 한글이 온전한 백업이 나오게 하세요. (결과는 같은 `/srv/backup/nightly.sql`)\n2. `verify.sh` 를 고쳐서 이런 백업을 `FAIL` 로 잡아내게 하세요. 온전한 백업은 계속 `OK`(종료 코드 0) 여야 합니다.\n\n'
     '운영 DB `crm` 은 바꾸지 마세요. (`verify.sh` 가 만드는 임시 DB 는 끝나면 지워지게 두세요.)',
     '물음표로 바뀐 것은 덤프를 뜰 때 이미 일어난 일입니다. 그리고 검증 스크립트가 무엇을 견주는지 보세요.',
     "head -c 400 /srv/backup/nightly.sql | tail -c 150; grep -m1 INSERT /srv/backup/nightly.sql | head -c 150     # ???\n"
     "sed -i 's/ --default-character-set=latin1//' /srv/backup/nightly.sh     # 서버 기본(utf8mb4)을 쓴다\nsh /srv/backup/nightly.sh\n"
     "cat > /srv/backup/verify.sh <<'EOF'\n#!/bin/sh\nF=\"$1\"\nmariadb -e 'DROP DATABASE IF EXISTS crm_verify; CREATE DATABASE crm_verify'\n"
     "mariadb crm_verify < \"$F\" || { echo FAIL; mariadb -e 'DROP DATABASE IF EXISTS crm_verify'; exit 1; }\n"
     "A=$(mariadb -N -e 'SELECT MD5(GROUP_CONCAT(name, city ORDER BY id)) FROM crm.customers')\nB=$(mariadb -N -e 'SELECT MD5(GROUP_CONCAT(name, city ORDER BY id)) FROM crm_verify.customers')\n"
     "mariadb -e 'DROP DATABASE IF EXISTS crm_verify'\n[ \"$A\" = \"$B\" ] && echo OK || { echo FAIL; exit 1; }\nEOF\n\n"
     "# latin1 로 연결해 덤프하면 서버가 한글을 latin1 로 바꿀 수 없어 ? 로 내보낸다 (되돌릴 수 없다). 행 수는 그대로라서 개수만 견주는 검증은 통과한다 → 내용(해시)까지 견준다",
     T5_SETUP,
     [chk('고친 스크립트로 뜬 백업을 복원하면 이름과 도시가 운영 DB 와 같다', LOC + RSF + "rm -f /srv/backup/nightly.sql; timeout 8 sh /srv/backup/nightly.sh >/dev/null 2>&1; [ -s /srv/backup/nightly.sql ] || exit 1; rs /srv/backup/nightly.sql chk772c; "
          f"r=$(mariadb -N --default-character-set=utf8mb4 -e \"SELECT ({T5_NAMES_MD5} FROM crm.customers) = ({T5_NAMES_MD5} FROM chk772c.customers)\" 2>/dev/null); rsend chk772c; [ \"$r\" = 1 ]"),
      chk('검증 스크립트가 글자가 깨진 백업을 통과시키지 않는다', LOC + "mariadb-dump --single-transaction --default-character-set=latin1 crm > /tmp/.lossy772.sql 2>/dev/null; timeout 8 sh /srv/backup/verify.sh /tmp/.lossy772.sql >/dev/null 2>&1; r=$?; "
          "rm -f /tmp/.lossy772.sql; mariadb -e 'DROP DATABASE IF EXISTS crm_verify' >/dev/null 2>&1; [ $r -ne 0 ] && [ $r -ne 124 ] && [ $r -ne 127 ]"),
      chk('검증 스크립트가 온전한 백업은 통과시킨다', LOC + "mariadb-dump --single-transaction --default-character-set=utf8mb4 crm > /tmp/.good772.sql 2>/dev/null; timeout 8 sh /srv/backup/verify.sh /tmp/.good772.sql >/dev/null 2>&1; r=$?; "
          "rm -f /tmp/.good772.sql; mariadb -e 'DROP DATABASE IF EXISTS crm_verify' >/dev/null 2>&1; [ $r -eq 0 ]"),
      chk('운영 DB 의 고객 수는 그대로다', "[ \"$(mariadb -N -e 'SELECT COUNT(*) FROM crm.customers')\" = 30 ]")])

# ---------------------------------------------------------------- 6 백업 뒤에 만든 표를 DROP
T6_SQL1 = ("DROP DATABASE IF EXISTS shop; CREATE DATABASE shop; USE shop; CREATE TABLE orders (id INT PRIMARY KEY, item VARCHAR(20) NOT NULL, qty INT NOT NULL) ENGINE=InnoDB; "
           + ins('orders', [(1, 'pen', 10), (2, 'cup', 20), (3, 'ink', 30), (4, 'pad', 40)]) + " RESET MASTER;")
T6_STEPS = ["UPDATE orders SET qty=qty+1 WHERE id=1",
            "CREATE TABLE refunds (id INT AUTO_INCREMENT PRIMARY KEY, order_id INT NOT NULL, amount INT NOT NULL, note VARCHAR(30)) ENGINE=InnoDB",
            "INSERT INTO refunds (order_id, amount, note) VALUES (2,500,'wrong size'),(3,1200,'damaged')",
            "INSERT INTO orders VALUES (5,'tape',7)",
            "INSERT INTO refunds (order_id, amount, note) VALUES (4,300,'late')",
            "UPDATE refunds SET amount=1500 WHERE id=2",
            "DROP TABLE refunds",
            "INSERT INTO orders VALUES (6,'clip',2)"]
T6_SETUP = (BINUP() + "; " + DIRS + "; " + sqlrun(T6_SQL1) + "; mariadb-dump --single-transaction --master-data=2 shop > /srv/backup/shop_nightly.sql; " + runs(T6_STEPS) + "; " + CLEAN)
b.nt('백업 뒤에 만든 표를 실수로 DROP 했다',
     '`shop` 의 `refunds` 표(환불 내역)를 누군가 실수로 `DROP TABLE` 했습니다. 이 표는 어젯밤 풀 백업 `/srv/backup/shop_nightly.sql`(`--master-data=2`)을 뜬 **뒤에 만들어진** 표라서 백업에는 없고, binlog(`/var/lib/mysql/mysql-bin.000001`)에만 흔적이 있습니다. 그 사이 `orders` 표에도 정상적인 변경이 있었고 사고 뒤에도 주문이 들어왔습니다.\n\n'
     '`refunds` 를 **지워지기 직전의 모습(행과 구조)** 으로 `shop` 에 되살리세요. `orders` 는 지금 상태 그대로여야 합니다 (변경이 두 번 적용되거나 사라지면 안 됩니다).',
     '운영 DB 에 binlog 를 그대로 재생하면 이미 반영된 다른 표의 변경이 또 적용됩니다. 이를 피할 방법을 mariadb-binlog --help 에서 찾아보세요.',
     "F=/var/lib/mysql/mysql-bin.000001\nSTART=$(grep -o 'MASTER_LOG_POS=[0-9]*' /srv/backup/shop_nightly.sql | cut -d= -f2)\n"
     "BAD=$(mariadb-binlog $F | awk '/^# at /{p=$3} /GTID [0-9]/{g=p} /^DROP TABLE/{print g}')     # DROP 이 시작하는 위치\n"
     "mariadb -e 'CREATE DATABASE rec'\nmariadb rec < /srv/backup/shop_nightly.sql\n"
     "mariadb-binlog --rewrite-db='shop->rec' --start-position=$START --stop-position=$BAD $F | mariadb\n"
     "mariadb -e 'RENAME TABLE rec.refunds TO shop.refunds; DROP DATABASE rec'\nmariadb -N shop -e 'SELECT * FROM refunds'\n\n"
     "# 임시 DB(rec)에서 백업 → binlog 재생을 끝내고, 필요한 표만 운영 DB 로 옮긴다. binlog 문장을 손으로 옮겨 적어도 되지만 실수하기 쉽다. 운영 shop 에 재생했다면 orders 의 변경이 두 번 적용되거나 (백업을 다시 풀면) 사고 뒤 주문이 사라진다",
     T6_SETUP,
     [eqrows('refunds 가 지워지기 직전의 행으로 돌아왔다', 'shop.refunds', "CONCAT(id,':',order_id,':',amount,':',note)", '1:2:500:wrong size;2:3:1500:damaged;3:4:300:late'),
      chk('refunds 의 열 구성과 자동 증가 기본 키가 그대로다', "[ \"$(mariadb -N -e \"SELECT GROUP_CONCAT(column_name,':',column_key,':',extra ORDER BY ordinal_position SEPARATOR ';') FROM information_schema.columns WHERE table_schema='shop' AND table_name='refunds'\")\" = 'id:PRI:auto_increment;order_id::;amount::;note::' ]"),
      eqrows('orders 는 지금 상태 그대로다 (사고 뒤 주문 포함, 두 번 적용 없음)', 'shop.orders', "CONCAT(id,':',item,':',qty)", '1:pen:11;2:cup:20;3:ink:30;4:pad:40;5:tape:7;6:clip:2')])

# ---------------------------------------------------------------- 7 시각이 9시간 어긋난 복원
T7_SRC = ("DROP DATABASE IF EXISTS kst_src; CREATE DATABASE kst_src; USE kst_src; "
          "CREATE TABLE orders (id INT PRIMARY KEY, item VARCHAR(20) NOT NULL, placed TIMESTAMP NULL DEFAULT NULL, shipped DATETIME NULL) ENGINE=InnoDB; SET time_zone='+09:00'; "
          "INSERT INTO orders VALUES (1,'pen','2026-11-20 09:00:00','2026-11-21 10:00:00'),(2,'cup','2026-11-20 18:30:00','2026-11-21 11:30:00'),"
          "(3,'ink','2026-11-20 23:45:00','2026-11-22 09:15:00'),(4,'pad','2026-11-21 00:10:00',NULL);")
T7_SETUP = (DBUP + "; " + DIRS + "; " + sqlrun(T7_SRC) + "; mariadb -e \"SET GLOBAL time_zone='+09:00'\"; mariadb-dump --skip-tz-utc kst_src > /srv/backup/old_server.sql; "
            "mariadb -e \"SET GLOBAL time_zone='SYSTEM'; DROP DATABASE kst_src; DROP DATABASE IF EXISTS shop; CREATE DATABASE shop\"; mariadb shop < /srv/backup/old_server.sql; " + CLEAN)
T7_Q = "mariadb -N -e \"SET time_zone='+00:00'; SELECT GROUP_CONCAT({c} ORDER BY id SEPARATOR ';') FROM shop.orders\" 2>/dev/null"
b.nt('복원한 주문 시각이 모두 9시간 어긋났다',
     '한국 시간(+09:00)으로 운영하던 옛 서버의 주문 표를 `/srv/backup/old_server.sql` 로 받아 이 서버(UTC)의 `shop.orders` 에 복원해 두었습니다. 그런데 앱이 보여 주는 주문 시각 중 **`placed`(TIMESTAMP) 열만 9시간 어긋나** 있습니다. 같은 주문의 `shipped`(DATETIME) 열은 맞습니다. 옛 서버에서 어느 순간에 만들어진 주문이면, 이 서버에서도 **같은 순간**으로 저장되어야 합니다.\n\n'
     '`shop.orders` 를 바로잡으세요. 서버의 시간대 설정은 바꾸지 않고, 열의 자료형도 그대로 둡니다. (`shipped` 의 값은 지금 그대로가 맞습니다.)',
     'TIMESTAMP 와 DATETIME 이 값을 저장하는 방식이 어떻게 다른지, 덤프 파일에 무엇이 적혀 있고 무엇이 없는지 보세요.',
     "head -30 /srv/backup/old_server.sql | grep -i 'time_zone'     # 시간대 줄이 없다 (--skip-tz-utc 로 뜬 덤프)\nmariadb -N -e 'SELECT @@global.time_zone, @@session.time_zone'\n"
     "mariadb --init-command=\"SET time_zone='+09:00'\" shop < /srv/backup/old_server.sql\nmariadb -N -e \"SET time_zone='+00:00'; SELECT id, placed, shipped FROM shop.orders\"\n\n"
     "# 덤프에는 TIMESTAMP 가 옛 서버 시간대의 글자('2026-11-20 09:00:00')로만 적혀 있고 시간대 정보가 없다. 복원 접속의 시간대가 UTC 이면 그 글자를 UTC 로 읽어 9시간 늦은 순간이 저장된다. 복원 접속을 +09:00 으로 맞추면 같은 순간이 된다 (DATETIME 은 글자 그대로라 영향 없음). "
     "이미 어긋난 값을 UPDATE 로 9시간 빼서 고쳐도 같은 결과다",
     T7_SETUP,
     [chk('placed 가 옛 서버에서 기록된 것과 같은 순간이다', "[ \"$(" + T7_Q.format(c="placed") + ")\" = '2026-11-20 00:00:00;2026-11-20 09:30:00;2026-11-20 14:45:00;2026-11-20 15:10:00' ]"),
      chk('shipped 는 그대로다', "[ \"$(" + T7_Q.format(c="IFNULL(shipped,'-')") + ")\" = '2026-11-21 10:00:00;2026-11-21 11:30:00;2026-11-22 09:15:00;-' ]"),
      chk('서버 시간대 설정과 열 자료형은 그대로다', "[ \"$(mariadb -N -e \"SELECT CONCAT(@@global.time_zone,',',(SELECT GROUP_CONCAT(column_type ORDER BY ordinal_position) FROM information_schema.columns WHERE table_schema='shop' AND table_name='orders'))\")\" = 'SYSTEM,int(11),varchar(20),timestamp,datetime' ]")])

# ---------------------------------------------------------------- 객관식·빈칸·순서
b.choice('덤프를 풀 때 자식 표가 먼저 와도 오류가 없는 이유',
         '`invoices` 표는 `orders` 표를 가리키는 외래 키를 갖고 있습니다. 덤프는 표 이름순으로 쓰이므로 복원할 때 `invoices` 의 행이 `orders` 보다 먼저 들어가는데도 오류 없이 끝났습니다. 알맞은 설명은?',
         '덤프 파일의 맨 앞쪽 주석 줄을 떠올려 보세요.',
         ['덤프가 외래 키 검사를 꺼 두고 넣기 때문이다. 부모 없는 자식 행이 덤프에 섞여 있어도 그대로 들어온다',
          '덤프에는 외래 키 정의가 들어 있지 않기 때문이다. 복원한 표에는 외래 키가 없어서 순서가 상관없다',
          '복원 중에 InnoDB 가 부모 표를 먼저 만들도록 순서를 알아서 고쳐 주기 때문이다. 어긋난 행은 남지 않는다',
          '부모가 없는 자식 행은 복원 중에 조용히 버려지기 때문이다. 오류는 없고 행 수만 줄어들 뿐이다'], 0,
         '`mariadb-dump` 는 파일 맨 앞에 `/*!40014 SET @OLD_FOREIGN_KEY_CHECKS=@@FOREIGN_KEY_CHECKS, FOREIGN_KEY_CHECKS=0 */` 를 넣고 끝에서 `FOREIGN_KEY_CHECKS=@OLD_FOREIGN_KEY_CHECKS` 로 되돌립니다. 검사가 꺼져 있어 부모가 아직 없어도 자식 행이 들어갑니다. 외래 키 정의(`CONSTRAINT`)는 덤프에 그대로 들어 있어 복원한 표에도 남습니다. 대신 덤프 자체가 어긋나 있으면(부모 없는 자식 행이 이미 있는 경우) 그 행도 오류 없이 복원됩니다. 복원이 성공했다는 것이 데이터가 맞다는 뜻은 아닙니다.')
b.fill('다른 DB 이름으로 바꿔 binlog 재생하기',
       'binlog 에 `shop` 으로 기록된 변경을 **`rec` 라는 임시 DB 에** 재생하려고 합니다. 명령을 완성하세요.',
       '이 옵션은 mariadb-binlog --help 에서 찾을 수 있습니다.',
       "mariadb-binlog --{0}='shop->rec' --start-position=4 /var/lib/mysql/mysql-bin.000001 | mariadb", ['rewrite-db', 'database', 'replace-db', 'rename-db', 'map-db'], [0],
       '`--rewrite-db=\'from->to\'` 는 `use` 로 지정된 기본 DB 가 from 인 이벤트를 to 로 바꿔 출력합니다. 운영 DB 를 건드리지 않고 임시 DB 에서 재생해 볼 때 씁니다. `shop.표` 처럼 DB 이름을 직접 적은 문장은 바뀌지 않습니다. `--database` 는 이름을 바꾸는 옵션이 아니라 그 DB 의 이벤트만 보이게 거르는 옵션입니다.')
b.order('백업 복원 리허설의 순서',
        '분기마다 최신 백업이 정말 되살아나는지 연습합니다. 운영 DB 는 건드리지 않고 임시 DB 에서만 합니다. 복원을 시도하기 전에 덤프 파일이 끝까지 쓰였는지부터 봅니다. 내용 비교는 복원이 끝난 뒤에 하고, 임시 DB 는 비교가 끝난 뒤에 지웁니다. 걸린 시간과 결과를 적어 두는 기록은 모든 정리가 끝난 뒤에 합니다. 알맞은 순서로 놓으세요.',
        '앞 단계가 끝나야 의미가 있는 일이 무엇인지 따라가 보세요.',
        ['임시 DB 에 덤프를 복원한다', '임시 DB 를 지운다', '덤프 파일의 마지막에 정상 종료 표시가 있는지 본다', '복원 소요 시간과 결과를 기록한다', '임시 DB 와 운영 DB 의 표 내용을 견준다'], [2, 0, 4, 1, 3],
        '파일 끝 확인 → 임시 DB 에 복원 → 내용 견주기 → 임시 DB 삭제 → 기록 순서입니다. 끝나지 않은 덤프로 복원을 시도하면 시간만 쓰고, 복원이 끝나야 견줄 것이 생기며, 견준 뒤에야 임시 DB 를 지워도 됩니다. 행 수만이 아니라 내용까지 견줘야 글자가 깨진 백업을 놓치지 않습니다.')

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    3: '''# 백업이 끝난 시각이 파일 끝에 있다
tail -1 /srv/backup/nightly.sql

# 실수 문장 위쪽 GTID 줄의 바로 위 '# at' 숫자가 실수가 시작하는 위치다
mariadb-binlog /var/lib/mysql/mysql-bin.000001 | grep -B8 'price = 0'

# 백업을 복원한다
mariadb shop < /srv/backup/nightly.sql

''' + EX + '''# 백업이 끝난 시각부터 실수 직전 위치까지 재생한다
mariadb-binlog --start-datetime='2026-12-23 02:28:20' --stop-position=1232 /var/lib/mysql/mysql-bin.000001 | mariadb
mariadb shop -e 'SELECT * FROM items'

# 백업이 끝난 시각 이후의 이벤트만 재생하면 백업에 이미 들어 있던 변경은 건너뛴다. 시각은 초 단위라서 백업과 같은 초에 일어난 변경이 있으면 위치로 정하는 편이 정확하다''',
    5: '''# 백업에 물음표가 들어 있는데도 검증은 OK 라고 한다
grep -m1 INSERT /srv/backup/nightly.sql | head -c 150
sh /srv/backup/verify.sh /srv/backup/nightly.sql

# 두 스크립트를 읽는다. 덤프는 latin1 로 뜨고 있고, 검증은 행 수(COUNT)만 견준다
cat /srv/backup/nightly.sh /srv/backup/verify.sh

# nightly.sh: latin1 을 utf8mb4 로 바꾼다 (vi 로 열어 고쳐도 된다)
sed -i 's/latin1/utf8mb4/' /srv/backup/nightly.sh

# verify.sh: 두 곳의 COUNT(*) 를 이름과 도시 전체의 해시로 바꾼다. 글자가 하나라도 다르면 값이 달라진다
sed -i 's/COUNT(\\*)/MD5(GROUP_CONCAT(name, city ORDER BY id))/' /srv/backup/verify.sh

# 고친 검증이 옛 백업을 FAIL 로 잡는지, 새 백업은 OK 인지 본다
sh /srv/backup/verify.sh /srv/backup/nightly.sql
sh /srv/backup/nightly.sh
sh /srv/backup/verify.sh /srv/backup/nightly.sql

# latin1 로 연결해 덤프하면 서버가 한글을 latin1 로 바꿀 수 없어 ? 로 내보낸다 (되돌릴 수 없다). 행 수는 그대로라서 개수만 견주는 검증은 통과한다''',
    6: '''# 시작 위치: 백업 파일 주석의 MASTER_LOG_POS 숫자
grep MASTER_LOG_POS /srv/backup/shop_nightly.sql

# DROP 위쪽 GTID 줄의 바로 위 '# at' 숫자가 끝 위치다
mariadb-binlog /var/lib/mysql/mysql-bin.000001 | grep -B8 '^DROP TABLE'

# 운영 shop 대신 임시 DB rec 에 백업을 푼다
mariadb -e 'CREATE DATABASE rec'
mariadb rec < /srv/backup/shop_nightly.sql

''' + EX + '''# shop 의 변경을 rec 에 적용하면서 DROP 직전까지 재생한다
mariadb-binlog --rewrite-db='shop->rec' --start-position=328 --stop-position=1616 /var/lib/mysql/mysql-bin.000001 | mariadb

# 되살아난 표만 운영 DB 로 옮기고 임시 DB 를 지운다
mariadb -e 'RENAME TABLE rec.refunds TO shop.refunds; DROP DATABASE rec'
mariadb shop -e 'SELECT * FROM refunds'

# 운영 shop 에 바로 재생했다면 orders 의 변경이 두 번 적용된다. binlog 문장을 손으로 옮겨 적어도 되지만 실수하기 쉽다''',
})

if __name__ == '__main__':
    preview(b)
