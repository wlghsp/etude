#!/usr/bin/env bash
# 미들웨어 나누기 마이그레이션 점검 (docs/specs/spec_middleware_split.md 수용 조건 1~5).
#   원본 DB(기본 etude, 나누기 전 상태)의 단원·세트·분야 설정을 임시 DB 로 복사하고, 미들웨어 분야 설정을
#   세 경우(비공개 행 / 공개 행 / 행 없음)로 두고 마이그레이션을 두 번씩 실행해 결과를 기대값과 비교한다.
#   사용법: scripts/check-middleware-split.sh            # DB 컨테이너 etude-db 기준
#           DB_CONTAINER=local scripts/check-middleware-split.sh   # 컨테이너 없이 로컬 mariadb 클라이언트로
# 실행마다 이름이 다른 임시 DB(split_check_*)를 만들었다가, 이 실행이 만든 것만 지운다. 원본 DB 는 읽기만 한다.
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
DB_CONTAINER="${DB_CONTAINER:-etude-db}"
SRC="${SRC_DB:-etude}"
MIGRATION="$ROOT/backend/db/migrations/2026-12-15_middleware_split.sql"
if [ "$DB_CONTAINER" = local ]; then
  root_sql() { mariadb -N --raw "$@"; }
else
  root_sql() { docker exec -i "$DB_CONTAINER" sh -c 'mariadb -uroot -p"$MYSQL_ROOT_PASSWORD" -N --raw '"$*"; }
fi
DB="split_check_$(date +%s)_$$"
CREATED=false
trap '$CREATED && echo "DROP DATABASE $DB;" | root_sql >/dev/null 2>&1 || true' EXIT

[ -f "$MIGRATION" ] || { echo "마이그레이션이 없습니다: $MIGRATION" >&2; exit 1; }
before="$(echo "SELECT COUNT(*) FROM $SRC.quest_set WHERE category = '미들웨어';" | root_sql)"
[ "$before" = 57 ] || { echo "원본 DB($SRC)의 미들웨어 세트가 57개가 아닙니다($before). 나누기 전 상태의 DB 로 실행하세요." >&2; exit 1; }

fail=0
check() { # 이름, 실제, 기대
  if [ "$2" = "$3" ]; then echo "  통과: $1"; else echo "  실패: $1 — 실제 [$2] 기대 [$3]"; fail=1; fi
}

# 기대: 분야별 세트 id(단원 순서대로), 단원 id
EXPECT_SETS="$(cat <<'EOF'
Elasticsearch	152	62
Elasticsearch	152	112
Elasticsearch	153	71
Elasticsearch	153	1019
Elasticsearch	153	76
Elasticsearch	153	1115
Elasticsearch	154	113
관측	144	57
관측	145	90
관측	145	103
관측	145	1052
관측	145	74
관측	145	88
관측	146	104
데이터베이스	31	767
데이터베이스	31	1051
데이터베이스	31	1054
로드밸런서	140	51
로드밸런서	140	63
로드밸런서	141	72
로드밸런서	141	84
로드밸런서	141	1023
로드밸런서	141	1025
로드밸런서	142	766
로드밸런서	142	70
로드밸런서	142	92
로드밸런서	143	98
메시지 큐	147	58
메시지 큐	147	66
메시지 큐	147	101
메시지 큐	147	86
메시지 큐	148	67
메시지 큐	148	89
메시지 큐	148	1015
메시지 큐	149	1012
메시지 큐	149	1040
메시지 큐	149	1053
메시지 큐	150	68
메시지 큐	150	1110
메시지 큐	150	1123
메시지 큐	151	114
메시지 큐	151	69
메시지 큐	151	73
메시지 큐	151	1007
배포 파이프라인	155	64
배포 파이프라인	155	82
배포 파이프라인	155	93
배포 파이프라인	156	1041
배포 파이프라인	156	1109
배포 파이프라인	156	1125
배포 파이프라인	157	110
배포 파이프라인	157	111
배포 파이프라인	157	1008
배포 파이프라인	157	1050
배포 파이프라인	158	116
시스템 설계	86	100
시스템 설계	86	115
EOF
)"
IDS="51,63,72,84,1023,1025,766,70,92,98,57,90,103,1052,74,88,104,58,66,101,86,67,89,1015,1012,1040,1053,68,1110,1123,114,69,73,1007,62,112,71,1019,76,1115,113,64,82,93,1041,1109,1125,110,111,1008,1050,116,767,1051,1054,100,115"
NEW_CATS="'로드밸런서','관측','메시지 큐','Elasticsearch','배포 파이프라인'"

run_case() { # 이름, 미들웨어 설정 SQL, 기대 is_public(새 분야)
  local name="$1" setting="$2" expect_pub="$3"
  echo "== 경우: $name"
  echo "DROP DATABASE IF EXISTS $DB; CREATE DATABASE $DB CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;" | root_sql
  CREATED=true
  root_sql "$DB" <<SQL
CREATE TABLE unit LIKE $SRC.unit; INSERT INTO unit SELECT * FROM $SRC.unit;
CREATE TABLE quest_set LIKE $SRC.quest_set; INSERT INTO quest_set SELECT * FROM $SRC.quest_set;
CREATE TABLE category_setting LIKE $SRC.category_setting;
CREATE TABLE category_access (category VARCHAR(50) NOT NULL, user_id INT NOT NULL, PRIMARY KEY (category, user_id));
INSERT INTO category_access VALUES ('미들웨어', 7), ('미들웨어', 9), ('도커', 7);
$setting
SQL
  for run in 1 2; do
    root_sql "$DB" < "$MIGRATION" || { echo "  실패: $run 번째 실행 오류"; fail=1; return; }
  done
  check "미들웨어 세트 0개 (조건 1)" "$(echo "SELECT COUNT(*) FROM quest_set WHERE category = '미들웨어';" | root_sql "$DB")" 0
  check "세트별 분야·단원 (조건 2)" "$(echo "SELECT category, unit_id, id FROM quest_set WHERE id IN ($IDS) ORDER BY category, unit_id, display_order;" | root_sql "$DB")" "$EXPECT_SETS"
  check "분야별 세트 수 (조건 2)" "$(echo "SELECT GROUP_CONCAT(n ORDER BY c SEPARATOR ',') FROM (SELECT category c, COUNT(*) n FROM quest_set WHERE category IN ($NEW_CATS) GROUP BY category) t;" | root_sql "$DB")" "7,7,10,17,11"
  check "Redis 세 세트만 비공개 세트 (조건 2)" "$(echo "SELECT GROUP_CONCAT(id ORDER BY id) FROM quest_set WHERE id IN ($IDS) AND is_public = FALSE;" | root_sql "$DB")" "767,1051,1054"
  check "새 분야 공개 설정 (조건 3)" "$(echo "SELECT GROUP_CONCAT(is_public ORDER BY category) FROM category_setting WHERE category IN ($NEW_CATS);" | root_sql "$DB")" "$expect_pub,$expect_pub,$expect_pub,$expect_pub,$expect_pub"
  check "접근 허용 복사 (조건 3)" "$(echo "SELECT COUNT(*) FROM category_access WHERE category IN ($NEW_CATS) AND user_id IN (7, 9);" | root_sql "$DB"),$(echo "SELECT COUNT(*) FROM category_access WHERE category IN ($NEW_CATS);" | root_sql "$DB")" "10,10"
  check "새 단원 19개 (조건 2)" "$(echo "SELECT COUNT(*) FROM unit WHERE id BETWEEN 140 AND 158 AND category IN ($NEW_CATS);" | root_sql "$DB")" 19
  check "옛 미들웨어 단원 지움 (조건 5)" "$(echo "SELECT COUNT(*) FROM unit WHERE category = '미들웨어';" | root_sql "$DB")" 0
  check "세트가 가리키는 단원이 모두 있음" "$(echo "SELECT COUNT(*) FROM quest_set s LEFT JOIN unit u ON u.id = s.unit_id WHERE s.unit_id IS NOT NULL AND u.id IS NULL;" | root_sql "$DB")" 0
}

run_case "미들웨어 비공개 행" "INSERT INTO category_setting VALUES ('미들웨어', FALSE);" 0
run_case "미들웨어 공개 행" "INSERT INTO category_setting VALUES ('미들웨어', TRUE);" 1
run_case "미들웨어 행 없음" "" 0

# 조건 5: 세트가 남은 옛 단원은 지우지 않는다
echo "== 경우: 옛 단원 13 에 다른 세트가 남아 있음"
echo "DROP DATABASE IF EXISTS $DB; CREATE DATABASE $DB CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;" | root_sql
root_sql "$DB" <<SQL
CREATE TABLE unit LIKE $SRC.unit; INSERT INTO unit SELECT * FROM $SRC.unit;
CREATE TABLE quest_set LIKE $SRC.quest_set; INSERT INTO quest_set SELECT * FROM $SRC.quest_set;
CREATE TABLE category_setting LIKE $SRC.category_setting;
CREATE TABLE category_access (category VARCHAR(50) NOT NULL, user_id INT NOT NULL, PRIMARY KEY (category, user_id));
UPDATE quest_set SET unit_id = 13 WHERE id = (SELECT MIN(id) FROM $SRC.quest_set WHERE category = '리눅스');
SQL
root_sql "$DB" < "$MIGRATION" || { echo "  실패: 실행 오류"; fail=1; }
check "세트가 남은 단원 13 은 남음 (조건 5)" "$(echo "SELECT COUNT(*) FROM unit WHERE id = 13;" | root_sql "$DB")" 1

if [ "$fail" = 0 ]; then echo "모두 통과"; else echo "실패가 있습니다"; exit 1; fi
