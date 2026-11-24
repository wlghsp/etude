#!/usr/bin/env bash
# 관리자 사용자별 이용 현황 SQL 점검 (docs/specs/spec_admin_user_usage.md 수용 조건 3).
#   서비스(backend/src/services/admin-stats.ts)의 USER_USAGE_SQL·USER_CATEGORY_SQL 을 그대로, 고정 데이터를 넣은 임시 DB(usage_check_*)에서
#   실행하고 사용자마다 기대값과 비교한다. 데이터: 관리자 활동(제외돼야 함), 7일 지난 기록, 같은 세트 재완료, 로그인 0회인 사람.
#   시각은 기준 시각(@t)에서 몇 초 전인지로 바꿔 정확히 비교한다(최근 로그인·마지막 학습을 시도·완료 중 더 최근 것으로 고르는지까지).
#   사용법: scripts/check-admin-user-usage-sql.sh
# 로컬 DB 컨테이너(etude-db)에 임시 DB 를 만들었다가, 이 실행이 만든 것만 지운다. 실제 데이터는 건드리지 않는다.
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
DB_CONTAINER="${DB_CONTAINER:-etude-db}"
root_sql() { docker exec -i "$DB_CONTAINER" sh -c 'mariadb -uroot -p"$MYSQL_ROOT_PASSWORD" -N --raw'; }
DB="usage_check_$(date +%s)_$$"
CREATED=false
trap '$CREATED && echo "DROP DATABASE $DB;" | root_sql >/dev/null 2>&1 || true' EXIT

USAGE_SQL="$(cd "$ROOT/backend" && npx tsx -e "import('./src/services/admin-stats.ts').then(m => process.stdout.write(m.USER_USAGE_SQL))")"
CATEGORY_SQL="$(cd "$ROOT/backend" && npx tsx -e "import('./src/services/admin-stats.ts').then(m => process.stdout.write(m.USER_CATEGORY_SQL))")"

echo "CREATE DATABASE $DB;" | root_sql
CREATED=true

actual="$(root_sql <<SQL
USE $DB;
SET @t = NOW();
-- 'Z' 는 DB 시각이 UTC 라는 전제다. 이 세션의 NOW() 가 UTC 가 아니면 아래 비교가 함께 어긋나 통과해 버리므로 먼저 확인한다
SELECT 'utc', TIMESTAMPDIFF(SECOND, UTC_TIMESTAMP(), NOW());
CREATE TABLE user LIKE etude.user; CREATE TABLE login_event LIKE etude.login_event; CREATE TABLE quest_attempt LIKE etude.quest_attempt;
CREATE TABLE set_completion LIKE etude.set_completion; CREATE TABLE quest_set LIKE etude.quest_set;
INSERT INTO user (id,name,email,password,role) VALUES
  (1,'a','a@example.com','x','admin'), (2,'b','b@example.com','x','member'),
  (3,'c','c@example.com','x','member'), (4,'d','d@example.com','x','member'), (5,'e','e@example.com','x','member');
-- 2: 최근 로그인은 1분 전(그 앞에 하루 전 로그인), 3: 10일 전 로그인만
INSERT INTO login_event (user_id,logged_in_at) VALUES (1,@t), (2,@t - INTERVAL 1 DAY), (2,@t - INTERVAL 1 MINUTE), (3,@t - INTERVAL 10 DAY), (5,@t - INTERVAL 3 DAY);
-- 마지막 학습: 2 는 시도(2분 전)가 완료(5분 전)보다 최근, 5 는 완료(4분 전)가 시도(1시간 전)보다 최근
INSERT INTO quest_attempt (user_id,quest_id,quest_set_id,session_id,attempted_at) VALUES
  (1,1,10,'s',@t), (2,1,10,'s',@t - INTERVAL 2 MINUTE), (4,1,10,'s',@t - INTERVAL 10 DAY), (5,1,10,'s',@t - INTERVAL 1 HOUR);
INSERT INTO quest_set (id,title,description,category) VALUES (10,'t','d','리눅스'), (20,'t','d','k8s');
INSERT INTO set_completion (user_id,quest_set_id,session_id,completed_at,quest_count,total_seconds,hint_free_count,solution_free_count) VALUES
  (2,10,'s1',@t - INTERVAL 5 MINUTE,5,100,5,5), (2,10,'s2',@t - INTERVAL 9 DAY,5,50,5,5), (3,20,'s3',@t - INTERVAL 20 DAY,5,30,5,5),
  (5,20,'s5',@t - INTERVAL 4 MINUTE,5,40,5,5), (1,20,'s4',@t,5,999,5,5);
SELECT id, logins_7d, completions_total, completions_7d, IFNULL(seconds_total,'NULL'),
       IFNULL(TIMESTAMPDIFF(SECOND, STR_TO_DATE(last_login_at, '%Y-%m-%dT%H:%i:%sZ'), @t),'NULL'), IFNULL(TIMESTAMPDIFF(SECOND, STR_TO_DATE(last_activity_at, '%Y-%m-%dT%H:%i:%sZ'), @t),'NULL'),
       IFNULL(last_login_at REGEXP '^[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}Z\$', 'NULL')
  FROM ($USAGE_SQL) x ORDER BY id;
SELECT user_id, category, cnt FROM ($CATEGORY_SQL) c ORDER BY user_id, category;
SQL
)"

# 사용자 줄: id 7일로그인 완료전체 완료7일 학습초 마지막로그인(기준 몇 초 전) 마지막학습(기준 몇 초 전) 시각이 UTC ISO(…Z) 형식인가
#   2: 로그인 2번(최근 것 60초 전), 같은 세트 두 번(하나는 9일 전), 시도(120초 전)가 완료(300초 전)보다 최근
#   3: 10일 전 로그인만(7일 값 0), 20일 전 완료
#   4: 로그인 없음, 10일 전 시도만
#   5: 3일 전 로그인, 완료(240초 전)가 시도(3600초 전)보다 최근
#   1(관리자)은 없어야 한다
# 분야 줄: user_id 분야 건수
# 첫 줄 utc 0: DB 세션 시각이 UTC 다
expected=$'utc\t0\n2\t2\t2\t1\t150\t60\t120\t1\n3\t0\t1\t0\t30\t864000\t1728000\t1\n4\t0\t0\t0\tNULL\tNULL\t864000\tNULL\n5\t1\t1\t1\t40\t259200\t240\t1\n2\t리눅스\t2\n3\tk8s\t1\n5\tk8s\t1'

if [ "$actual" = "$expected" ]; then
  echo "사용자별 이용 현황 SQL 점검 통과"
else
  echo "사용자별 이용 현황 SQL 점검 실패"
  echo "기대:"; echo "$expected"
  echo "실제:"; echo "$actual"
  exit 1
fi
