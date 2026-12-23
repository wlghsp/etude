import sys, os, base64; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 1072: 시스템 설계 단원 91(여러 고객사 나눠 쓰기) 실습 2 — 진짜 MariaDB 로 고객사 단위 운영. 877 뒤에 둔다.
# 근거: 2026-12-05 실습 비율 보강(Jiho "진행하시죠", 시스템 설계 19.3% → 29% 목표). 단원 91 은 16%(퀴즈 875·876, 실습 877).
#   번호 1070~1099 (1050~1059 소진, 1063~1069 는 OpenStack 몫).
# 비교한 세트: 875(나누는 방식·전용 DB·고객사 조건 빠뜨림·한 고객사만 되살리기 퀴즈), 876(고객사 DB 500개 스키마 변경 실패·전체 통계 퀴즈),
#   877(셸 앱에서 고객사 조건·주소의 고객사 이름·고객사별 큐), DB 분야의 GRANT·뷰·mysqldump 복원 실습(권한·백업 단원).
#   겹치지 않게: 고객사 전용 뷰와 계정으로 다른 회사 행을 아예 못 보게 하기, 전체 백업에서 한 고객사의 지운 행만 되살리기,
#   고객사 DB 여러 개에 걸다가 중간에 멈춘 스키마 변경 마저 걸기, 고객사 DB 에 흩어진 사용량을 한 표로 모으기를 다룬다.
# 샌드박스 linux-db(MariaDB 10.6). 학습자는 root. 고객사 수·행 수는 실행마다 무작위.

def put(path, text):
    return f"echo {base64.b64encode(text.encode()).decode()} | base64 -d > {path}"

def setup(body):
    return (DBUP + "; rm -rf /srv/lab /srv/.lab* /tmp/*.txt /tmp/*.sql; mkdir -p /srv/lab; "
            + put('/srv/.lab_s.sh', 'set -e\ncd /srv/lab\n' + body) + "; sh /srv/.lab_s.sh; rc=$?; rm -f /srv/.lab_s.sh; [ $rc = 0 ]")

def q(sql, db='saas'):
    return f'"$(mariadb -N {db} -e "{sql}" 2>/dev/null)"'

DROP_TENANTS = "for d in $(mariadb -N -e \"SHOW DATABASES LIKE 't\\_%'\"); do mariadb -e \"DROP DATABASE $d\"; done\n"

b = SetBuilder(1072, '고객사 나눠 쓰기 실습 2: 고객사 전용 뷰와 계정, 한 고객사만 되살리기, 멈춘 스키마 변경, 흩어진 사용량 모으기',
               '진짜 MariaDB 로 여러 고객사를 한 서비스에서 운영할 때의 일을 직접 합니다. 고객사 전용 뷰와 계정으로 다른 회사 행을 아예 볼 수 없게 하고, '
               '전체 백업에서 한 고객사가 실수로 지운 행만 되살리고, 고객사 DB 여러 개에 걸다가 중간에 멈춘 스키마 변경을 마저 걸고, 고객사 DB 에 흩어진 사용량을 한 표로 모읍니다.',
               'linux-db', '시스템 설계', 91, 0, '🏢',
               [{"title": "MariaDB: CREATE VIEW", "url": "https://mariadb.com/kb/en/create-view/"},
                {"title": "MariaDB: GRANT", "url": "https://mariadb.com/kb/en/grant/"},
                {"title": "MariaDB: mariadb-dump", "url": "https://mariadb.com/kb/en/mariadb-dump/"},
                {"title": "MariaDB: ALTER TABLE (IF NOT EXISTS)", "url": "https://mariadb.com/kb/en/alter-table/"}], 1072)
b.use_case = '여러 고객사가 같이 쓰는 서비스에서 데이터가 섞여 보이거나, 한 고객사만 복구·변경·집계해야 할 때 DB 에서 직접 처리할 수 있어요.'

BASE = r'''mariadb -e "DROP DATABASE IF EXISTS saas; DROP DATABASE IF EXISTS restore_tmp; CREATE DATABASE saas; USE saas;
CREATE TABLE invoices (id INT PRIMARY KEY, tenant VARCHAR(20) NOT NULL, amount INT NOT NULL, memo VARCHAR(40) NOT NULL, KEY (tenant)) ENGINE=InnoDB;
INSERT INTO invoices SELECT seq, ELT(seq % 3 + 1, 'acme', 'beta', 'gamma'), seq * 13 % 9000 + 100, CONCAT('inv-', seq) FROM seq_1_to_$n;"
'''
N = "n=$(( $(od -An -tu2 -N2 /dev/urandom | tr -d ' ') % 200 + 300 ))\n"

# 1 고객사 전용 뷰와 계정
S1 = setup(N + BASE + "mariadb -e \"DROP USER IF EXISTS 'acme_report'@'localhost'\"\n")
b.nt('고객사 전용 뷰와 계정으로 다른 회사 행을 아예 못 보게',
     '`saas.invoices` 는 고객사 `acme`, `beta`, `gamma` 의 청구서가 `tenant` 열로 구분되어 한 표에 있습니다. acme 의 보고서 도구가 이 표를 직접 읽다가 `WHERE tenant=...` 를 빠뜨려 다른 회사 청구서가 나간 적이 있습니다.\n\n'
     '1. acme 의 행만 보이는 뷰 `saas.acme_invoices` 를 만드세요(열은 `id, amount, memo`).\n'
     '2. 보고서 계정 `\'acme_report\'@\'localhost\'`(비밀번호 `Rep0rt!acme`)을 만들고, **그 뷰만** 읽을 수 있게 권한을 주세요. 이 계정은 `invoices` 표를 직접 읽을 수 없어야 합니다.',
     '`CREATE VIEW 이름 AS SELECT ... WHERE tenant = \'acme\'`, `CREATE USER ... IDENTIFIED BY ...`, `GRANT SELECT ON saas.acme_invoices TO ...` 입니다. 데이터베이스 전체(`saas.*`)에 주면 원래 표도 보입니다. '
     '확인: `mariadb -u acme_report -p\'Rep0rt!acme\' saas -e "SELECT COUNT(*) FROM invoices"` 가 거절되어야 합니다.',
     "mariadb saas -e \"CREATE VIEW acme_invoices AS SELECT id, amount, memo FROM invoices WHERE tenant = 'acme'\"\n"
     "mariadb -e \"CREATE USER 'acme_report'@'localhost' IDENTIFIED BY 'Rep0rt!acme'; GRANT SELECT ON saas.acme_invoices TO 'acme_report'@'localhost'\"\n"
     "mariadb -u acme_report -p'Rep0rt!acme' saas -e \"SELECT COUNT(*) FROM acme_invoices\"\nmariadb -u acme_report -p'Rep0rt!acme' saas -e \"SELECT COUNT(*) FROM invoices\"   # 거절\n\n"
     "# 앱 코드가 매번 조건을 붙이는 방식은 한 번 빠뜨리면 샌다. 고객사 전용 뷰·계정처럼 DB 쪽에서 못 보게 막으면 실수가 있어도 다른 회사 데이터가 나가지 않는다(PostgreSQL 이면 행 수준 보안)",
     S1,
     [chk('보고서 계정으로 뷰를 읽으면 acme 의 행만 모두 보인다',
          '[ "$(mariadb -N -u acme_report -p"Rep0rt!acme" saas -e "SELECT COUNT(*), SUM(amount) FROM acme_invoices" 2>/dev/null)" = "$(mariadb -N saas -e "SELECT COUNT(*), SUM(amount) FROM invoices WHERE tenant=\'acme\'")" ]'),
      chk('뷰의 열이 id, amount, memo 다',
          '[ ' + q("SELECT GROUP_CONCAT(COLUMN_NAME ORDER BY ORDINAL_POSITION) FROM information_schema.COLUMNS WHERE TABLE_SCHEMA='saas' AND TABLE_NAME='acme_invoices'") + ' = "id,amount,memo" ]'),
      chk('보고서 계정은 invoices 표를 직접 읽을 수 없다',
          'mariadb -u acme_report -p"Rep0rt!acme" saas -e "SELECT 1" >/dev/null 2>&1 && ! mariadb -u acme_report -p"Rep0rt!acme" saas -e "SELECT COUNT(*) FROM invoices" >/dev/null 2>&1')])

# 2 한 고객사만 되살리기
S2 = setup(N + BASE + r'''mariadb-dump --single-transaction saas > /srv/lab/saas_backup.sql
mariadb saas -e "UPDATE invoices SET memo = CONCAT(memo, '-paid') WHERE tenant IN ('acme', 'gamma') AND id % 4 = 0;
  INSERT INTO invoices SELECT seq + 10000, ELT(seq % 2 + 1, 'acme', 'gamma'), 500, CONCAT('new-', seq) FROM seq_1_to_20;
  DELETE FROM invoices WHERE tenant = 'beta' AND id % 5 <> 0;
  UPDATE invoices SET memo = CONCAT(memo, '-late') WHERE tenant = 'beta';"
mariadb -N saas -e "SELECT COUNT(*), SUM(amount) FROM invoices WHERE tenant <> 'beta'" > /srv/.lab_others
mariadb -N saas -e "SELECT id, memo FROM invoices WHERE tenant = 'beta' ORDER BY id" > /srv/.lab_kept
''')
b.nt('전체 백업에서 한 고객사가 지운 행만 되살리기',
     '고객사 `beta` 가 어제 실수로 청구서를 대량으로 지웠습니다(남은 beta 행은 그 뒤에 메모를 고쳤습니다). `/srv/lab/saas_backup.sql` 은 지우기 전에 받은 `saas` 데이터베이스 **전체** 백업입니다. 다른 고객사는 백업 뒤에도 계속 일해서 행이 바뀌고 늘었습니다.\n\n'
     '**beta 의 지워진 행만** 백업에서 되살려 `saas.invoices` 에 넣으세요. 남아 있던 beta 행(고친 메모)과 다른 고객사의 행은 그대로여야 합니다. 백업을 `saas` 에 그대로 부으면 다른 고객사의 최근 작업이 사라집니다.',
     '백업을 다른 데이터베이스(예: `restore_tmp`)에 먼저 풀고(`CREATE DATABASE restore_tmp` 뒤 `mariadb restore_tmp < 백업파일`), '
     '`INSERT INTO saas.invoices SELECT * FROM restore_tmp.invoices r WHERE r.tenant = \'beta\' AND r.id NOT IN (SELECT id FROM saas.invoices)` 처럼 없는 행만 넣습니다. 끝나면 임시 DB 는 지워도 됩니다.',
     "mariadb -e \"CREATE DATABASE restore_tmp\"\nmariadb restore_tmp < /srv/lab/saas_backup.sql\n"
     "mariadb -e \"INSERT INTO saas.invoices SELECT r.* FROM restore_tmp.invoices r LEFT JOIN saas.invoices s ON s.id = r.id WHERE r.tenant = 'beta' AND s.id IS NULL\"\n"
     "mariadb -e \"DROP DATABASE restore_tmp\"\nmariadb saas -e \"SELECT tenant, COUNT(*) FROM invoices GROUP BY tenant\"\n\n"
     "# 여러 고객사가 한 DB 를 쓰면 백업도 한 덩어리라, 한 고객사만 되돌리려면 옆에 풀어서 골라 옮겨야 한다. 고객사마다 DB 를 나누면 이 일이 쉬워지는 대신 운영할 DB 가 늘어난다",
     S2,
     [chk('beta 의 행 수가 백업 때와 같다',
          'mariadb -e "DROP DATABASE IF EXISTS lab_chk; CREATE DATABASE lab_chk" && mariadb lab_chk < /srv/lab/saas_backup.sql && '
          '[ "$(mariadb -N saas -e "SELECT COUNT(*), SUM(amount) FROM invoices WHERE tenant=\'beta\'")" = "$(mariadb -N lab_chk -e "SELECT COUNT(*), SUM(amount) FROM invoices WHERE tenant=\'beta\'")" ]; r=$?; mariadb -e "DROP DATABASE IF EXISTS lab_chk"; [ $r = 0 ]'),
      chk('남아 있던 beta 행의 고친 메모는 그대로다',
          '[ "$(mariadb -N saas -e "SELECT s.id, s.memo FROM invoices s WHERE s.tenant = \'beta\' AND s.memo LIKE \'%-late\' ORDER BY s.id")" = "$(cat /srv/.lab_kept)" ]'),
      chk('다른 고객사의 행은 그대로다', '[ ' + q("SELECT COUNT(*), SUM(amount) FROM invoices WHERE tenant <> 'beta'") + ' = "$(cat /srv/.lab_others)" ]')])

# 3 멈춘 스키마 변경 마저 걸기
S3 = setup(DROP_TENANTS + r'''k=$(( $(od -An -tu2 -N2 /dev/urandom | tr -d ' ') % 4 + 6 ))
for i in $(seq 1 $k); do
  d=t_c$(printf %02d $i)
  mariadb -e "CREATE DATABASE $d; CREATE TABLE $d.events (id INT AUTO_INCREMENT PRIMARY KEY, kind VARCHAR(20) NOT NULL) ENGINE=InnoDB; USE $d; INSERT INTO $d.events (kind) SELECT 'login' FROM seq_1_to_$((i * 3))"
done
stop=$(( $(od -An -tu2 -N2 /dev/urandom | tr -d ' ') % (k - 3) + 2 ))
cat > /srv/lab/migrate.sh <<EOF
#!/bin/sh
# 고객사 DB 마다 events 에 created_at 열을 더한다. 어제 돌리다가 중간에 끊겼다
for d in \$(mariadb -N -e "SHOW DATABASES LIKE 't\\\\_%'"); do
  mariadb -e "ALTER TABLE \$d.events ADD COLUMN created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP" || exit 1
  echo "\$d done"
done
EOF
chmod +x /srv/lab/migrate.sh
for i in $(seq 1 $stop); do mariadb -e "ALTER TABLE t_c$(printf %02d $i).events ADD COLUMN created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP"; done
echo $k > /srv/.lab_k
for i in $(seq $((stop + 1)) $k); do printf 't_c%02d\n' $i; done > /srv/.lab_pending
''')
b.nt('고객사 DB 여러 개에 걸다가 멈춘 스키마 변경 마저 걸기',
     '고객사마다 DB(`t_c01`, `t_c02`, ...)가 있고, 어제 `/srv/lab/migrate.sh` 로 모든 고객사의 `events` 표에 `created_at` 열을 더하다가 **중간에 끊겼습니다**. 어디까지 됐는지는 기록이 없습니다.\n\n'
     '1. 아직 `created_at` 이 **없는** 고객사 DB 이름을 한 줄에 하나씩(이름 순) `/tmp/pending.txt` 에 쓰세요.\n'
     '2. 모든 고객사 DB 의 `events` 에 `created_at`(`DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP`)이 있게 마저 거세요. 몇 번을 다시 돌려도 안전하게(이미 있는 DB 에서 오류가 나지 않게) `migrate.sh` 를 고쳐 돌려도 됩니다.',
     '열이 있는지는 `information_schema.COLUMNS` 에서 `TABLE_NAME=\'events\' AND COLUMN_NAME=\'created_at\'` 인 `TABLE_SCHEMA` 로 봅니다. 지금 `migrate.sh` 를 그대로 돌리면 이미 된 첫 DB 에서 `Duplicate column` 으로 멈춥니다. '
     'MariaDB 는 `ADD COLUMN IF NOT EXISTS` 를 지원합니다.',
     "mariadb -N -e \"SELECT SCHEMA_NAME FROM information_schema.SCHEMATA WHERE SCHEMA_NAME LIKE 't\\_%' AND SCHEMA_NAME NOT IN (SELECT TABLE_SCHEMA FROM information_schema.COLUMNS WHERE TABLE_NAME = 'events' AND COLUMN_NAME = 'created_at') ORDER BY 1\" > /tmp/pending.txt\ncat /tmp/pending.txt\n"
     "sed -i 's/ADD COLUMN created_at/ADD COLUMN IF NOT EXISTS created_at/' /srv/lab/migrate.sh\n/srv/lab/migrate.sh\n/srv/lab/migrate.sh   # 다시 돌려도 안전\n\n"
     "# DB 가 수백 개면 중간 실패는 늘 생긴다. 변경은 몇 번을 다시 돌려도 같은 결과가 되게(멱등) 쓰고, 어디까지 됐는지 DB 에서 직접 확인할 수 있게 한다",
     S3,
     [chk('created_at 이 없던 고객사 DB 를 이름 순으로 적었다',
          '[ "$(grep "^t_" /tmp/pending.txt 2>/dev/null | tr -d " \\r" | paste -sd,)" = "$(paste -sd, /srv/.lab_pending)" ]'),
      chk('모든 고객사 DB 의 events 에 created_at 이 있다',
          '[ ' + q("SELECT COUNT(*) FROM information_schema.COLUMNS WHERE TABLE_SCHEMA LIKE 't\\\\_c%' AND TABLE_NAME='events' AND COLUMN_NAME='created_at' AND IS_NULLABLE='NO'", '') + ' = "$(cat /srv/.lab_k)" ]'),
      chk('기존 행은 그대로다', 'k=$(cat /srv/.lab_k); for i in $(seq 1 $k); do [ "$(mariadb -N -e "SELECT COUNT(*) FROM t_c$(printf %02d $i).events")" = $((i * 3)) ] || exit 1; done')])

# 4 흩어진 사용량 모으기
S4 = setup(DROP_TENANTS + r'''mariadb -e "DROP DATABASE IF EXISTS ops; CREATE DATABASE ops"
k=$(( $(od -An -tu2 -N2 /dev/urandom | tr -d ' ') % 4 + 5 ))
for i in $(seq 1 $k); do
  d=t_x$(tr -dc a-z </dev/urandom | head -c 5)
  m=$(( $(od -An -tu2 -N2 /dev/urandom | tr -d ' ') % 300 + 10 ))
  mariadb -e "CREATE DATABASE $d; CREATE TABLE $d.api_calls (id INT AUTO_INCREMENT PRIMARY KEY, called_at DATETIME NOT NULL) ENGINE=InnoDB;
    USE $d; INSERT INTO $d.api_calls (called_at) SELECT NOW() - INTERVAL seq HOUR FROM seq_1_to_$m WHERE seq NOT BETWEEN 150 AND 186;"
  echo "$d $(mariadb -N -e "SELECT COUNT(*) FROM $d.api_calls WHERE called_at >= NOW() - INTERVAL 7 DAY")" >> /srv/.lab_usage
done
sort /srv/.lab_usage -o /srv/.lab_usage
''')
b.nt('고객사 DB 에 흩어진 지난 7일 사용량을 한 표로 모으기',
     '고객사마다 DB(`t_` 로 시작, 몇 개인지는 그때그때 다름)가 있고 그 안의 `api_calls` 표에 API 호출 시각(`called_at`)이 쌓입니다. 요금 정산 때문에 **고객사별 지난 7일(`called_at >= NOW() - INTERVAL 7 DAY`) 호출 수**를 한 표로 모아야 합니다.\n\n'
     '`ops.usage_7d` 표(열 `tenant_db VARCHAR(64)`, `calls INT`)를 만들고, 모든 고객사 DB 에 대해 한 줄씩 넣으세요.',
     '고객사 DB 목록은 `SHOW DATABASES LIKE \'t\\_%\'` 로 얻습니다(`_` 는 한 글자 와일드카드라 `\\_` 로 씁니다). 셸 반복문으로 DB 마다 '
     '`INSERT INTO ops.usage_7d SELECT \'이름\', COUNT(*) FROM 이름.api_calls WHERE ...` 를 돌리거나, `UNION ALL` 쿼리를 만들어 한 번에 넣습니다.',
     "mariadb -e \"CREATE TABLE ops.usage_7d (tenant_db VARCHAR(64), calls INT)\"\n"
     "for d in $(mariadb -N -e \"SHOW DATABASES LIKE 't\\_%'\"); do\n  mariadb -e \"INSERT INTO ops.usage_7d SELECT '$d', COUNT(*) FROM $d.api_calls WHERE called_at >= NOW() - INTERVAL 7 DAY\"\ndone\n"
     "mariadb -e \"SELECT * FROM ops.usage_7d ORDER BY calls DESC\"\n\n"
     "# 고객사별 DB 는 섞임·복구에 강한 대신, 전체를 보는 일은 DB 마다 돌아 모아야 한다. 정산·통계용으로는 각 DB 에서 정해진 시각에 숫자를 한 곳(분석용 DB)으로 보내 두는 경우가 많다",
     S4,
     [chk('ops.usage_7d 에 고객사마다 한 줄씩 맞는 호출 수가 있다',
          '[ "$(mariadb -N -e "SELECT tenant_db, calls FROM ops.usage_7d ORDER BY tenant_db" 2>/dev/null | tr "\\t" " ")" = "$(cat /srv/.lab_usage)" ]')])

b.choice('고객사 조건을 앱 코드에만 맡기면',
         '여러 고객사가 한 표를 쓰고, 모든 쿼리에 `WHERE tenant = ?` 를 붙이는 것은 앱 개발자의 몫으로 정했습니다. 가장 큰 위험은?',
         '쿼리가 수백 개로 늘고, 급하게 만든 보고서 쿼리도 생긴다고 생각해 보세요.',
         ['한 곳에서라도 조건을 빠뜨리면 다른 회사 데이터가 그대로 나간다', '쿼리가 느려져 모든 화면이 두 배로 느려진다', '고객사가 늘면 표를 새로 만들어야 한다', 'tenant 열 때문에 백업이 불가능해진다'], 0,
         '조건이 사람의 습관에만 기대면 한 번의 실수가 곧 데이터 유출입니다. 그래서 공통 쿼리 계층에서 강제로 붙이거나, DB 쪽 뷰·계정·행 수준 보안으로 막고, 테스트에서 다른 고객사로 접근해 보는 검사를 둡니다. tenant 열에 인덱스가 있으면 속도 문제는 크지 않습니다.')

b.fill('몇 번 돌려도 안전한 열 추가',
       '고객사 DB 수백 개에 같은 변경을 거는 스크립트가 중간에 끊겨도 처음부터 다시 돌릴 수 있게, 이미 열이 있으면 건너뛰는 MariaDB 문장의 빈칸을 고르세요.',
       '"없으면" 이라는 뜻의 세 낱말이 ADD COLUMN 뒤에 붙습니다.',
       'ALTER TABLE events ADD COLUMN {0} created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP;',
       ['IF NOT EXISTS', 'OR REPLACE', 'IGNORE', 'IF EXISTS'], [0],
       'MariaDB 는 `ADD COLUMN IF NOT EXISTS` 로 이미 있는 열이면 경고만 남기고 넘어갑니다. 이런 멱등 문장이면 실패한 지점을 따로 기록하지 않아도 전체를 다시 돌릴 수 있습니다. MySQL 에는 이 문법이 없어 information_schema 로 먼저 확인합니다.')

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import plain
plain(b, {
    3: '''mariadb -N -e "SELECT SCHEMA_NAME FROM information_schema.SCHEMATA WHERE SCHEMA_NAME LIKE 't\\_%' AND SCHEMA_NAME NOT IN (SELECT TABLE_SCHEMA FROM information_schema.COLUMNS WHERE TABLE_NAME = 'events' AND COLUMN_NAME = 'created_at') ORDER BY 1" > /tmp/pending.txt
cat /tmp/pending.txt

# 열이 이미 있으면 건너뛰게 한다(IF NOT EXISTS)
```edit /srv/lab/migrate.sh
 for d in $(mariadb -N -e "SHOW DATABASES LIKE 't\\\\_%'"); do
-  mariadb -e "ALTER TABLE $d.events ADD COLUMN created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP" || exit 1
+  mariadb -e "ALTER TABLE $d.events ADD COLUMN IF NOT EXISTS created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP" || exit 1
   echo "$d done"
```

/srv/lab/migrate.sh
/srv/lab/migrate.sh   # 다시 돌려도 안전

# DB 가 수백 개면 중간 실패는 늘 생긴다. 변경은 몇 번을 다시 돌려도 같은 결과가 되게(멱등) 쓰고, 어디까지 됐는지 DB 에서 직접 확인할 수 있게 한다'''
}, no_run=[3])

if __name__ == '__main__':
    preview(b)
