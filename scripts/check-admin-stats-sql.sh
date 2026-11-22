#!/usr/bin/env bash
# 관리자 이용 통계 SQL 점검 (docs/specs/spec_admin_stats.md).
#   서비스(backend/src/services/admin-stats.ts)의 SQL 문자열을 그대로, 고정 데이터를 넣은 임시 DB(stats_check_*)에서 실행하고
#   지표마다 기대값과 비교한다. 데이터에는 관리자 활동, 7일 지난 기록, 같은 세트 재완료, 작성자 없는 피드백을 섞었다.
#   사용법: scripts/check-admin-stats-sql.sh
# 로컬 DB 컨테이너(etude-db)에 실행마다 이름이 다른 임시 DB 를 만들었다가, 이 실행이 만든 것만 지운다. 실제 데이터는 건드리지 않는다.
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
DB_CONTAINER="${DB_CONTAINER:-etude-db}"
root_sql() { docker exec -i "$DB_CONTAINER" sh -c 'mariadb -uroot -p"$MYSQL_ROOT_PASSWORD" -N --raw'; }
DB="stats_check_$(date +%s)_$$"
CREATED=false
trap '$CREATED && echo "DROP DATABASE $DB;" | root_sql >/dev/null 2>&1 || true' EXIT

SUMMARY_SQL="$(cd "$ROOT/backend" && npx tsx -e "import('./src/services/admin-stats.ts').then(m => process.stdout.write(m.STATS_SUMMARY_SQL))")"

# 이미 같은 이름이 있으면 CREATE 가 실패해 멈춘다 (기존 DB 를 지우지 않는다)
echo "CREATE DATABASE $DB;" | root_sql
CREATED=true

actual="$(root_sql <<SQL
USE $DB;
CREATE TABLE user LIKE etude.user; CREATE TABLE login_event LIKE etude.login_event; CREATE TABLE quest_attempt LIKE etude.quest_attempt;
CREATE TABLE set_completion LIKE etude.set_completion; CREATE TABLE feedback LIKE etude.feedback; CREATE TABLE quest_set LIKE etude.quest_set;
INSERT INTO user (id,name,email,password,role,password_changed_at) VALUES
  (1,'a','a@example.com','x','admin',NOW()), (2,'b','b@example.com','x','member',NOW()),
  (3,'c','c@example.com','x','member',NULL), (4,'d','d@example.com','x','member',NULL);
INSERT INTO login_event (user_id,logged_in_at) VALUES (1,NOW()), (2,NOW()), (2,NOW() - INTERVAL 1 DAY), (3,NOW() - INTERVAL 10 DAY);
INSERT INTO quest_attempt (user_id,quest_id,quest_set_id,session_id,attempted_at) VALUES
  (1,1,10,'s',NOW()), (2,1,10,'s',NOW()), (2,2,10,'s',NOW()), (4,1,10,'s',NOW() - INTERVAL 10 DAY);
INSERT INTO quest_set (id,title,description,category) VALUES (10,'t','d','리눅스'), (20,'t','d','k8s');
INSERT INTO set_completion (user_id,quest_set_id,session_id,completed_at,quest_count,total_seconds,hint_free_count,solution_free_count) VALUES
  (2,10,'s1',NOW(),5,100,5,5), (2,10,'s2',NOW() - INTERVAL 9 DAY,5,50,5,5), (3,20,'s3',NOW() - INTERVAL 20 DAY,5,30,5,5), (1,20,'s4',NOW(),5,999,5,5);
INSERT INTO feedback (user_id,page,body,created_at) VALUES (NULL,'home','x',NOW()), (2,'home','y',NOW() - INTERVAL 30 DAY);
$SUMMARY_SQL;
SQL
)"

# 열 순서: members first_login password_changed active_login_7d active_learning_7d completions_total completions_7d
#          completion_people seconds_total seconds_7d feedback_total feedback_7d by_category
expected=$'3\t2\t1\t1\t1\t3\t1\t2\t180\t100\t2\t1\t[{"category": "리눅스", "count": 2},{"category": "k8s", "count": 1}]'

if [ "$actual" = "$expected" ]; then
  echo "관리자 통계 SQL 점검 통과"
else
  echo "관리자 통계 SQL 점검 실패"
  echo "기대: $expected"
  echo "실제: $actual"
  exit 1
fi
