#!/usr/bin/env bash
# 새 설치용 콘텐츠 스냅샷을 만든다 (docs/specs/spec_seed_snapshot.md).
#   콘텐츠 표(unit, sandbox, quest_set, quest, category_xp_weight)의 모든 행과 마이그레이션 적용 기록(schema_migrations)을 덤프해 표준 출력으로 낸다.
#   계정·학습 기록·피드백·공개 범위 설정은 넣지 않는다.
#   사용법: t=$(mktemp backend/db/snapshot.XXXXXX.tmp) && scripts/seed-snapshot.sh --ssh "-i 키 사용자@서버" > "$t" && mv "$t" backend/db/02_content_snapshot.sql || rm -f "$t"
#           (--ssh 없이 실행하면 로컬 DB 컨테이너 etude-db 에서 뽑는다. 기준은 보통 운영이다)
#   실패하면 0 이 아닌 값으로 끝난다. 기존 스냅샷이 비지 않도록 같은 폴더의 임시 파일(.tmp 는 DB 초기화 때 실행되지 않는다)로 받은 뒤 바꾼다.
#   배포(마이그레이션)가 끝난 뒤, 다른 배포가 돌지 않는 동안 뽑는다 (migrate.sh 는 SQL 실행과 적용 기록을 따로 한다).
# 읽기만 한다. 비밀번호는 컨테이너 환경변수를 쓴다.
set -euo pipefail

DB_CONTAINER="${DB_CONTAINER:-etude-db}"
SSH_ARGS=""
if [ "${1:-}" = "--ssh" ]; then SSH_ARGS="${2:?--ssh 뒤에 접속 대상을 적어 주세요}"; fi

DUMP_OPTS='--single-transaction --skip-extended-insert --complete-insert --skip-comments --skip-dump-date --skip-triggers --default-character-set=utf8mb4'
CMD="docker exec $DB_CONTAINER sh -c 'mariadb-dump -uroot -p\"\$MYSQL_ROOT_PASSWORD\" $DUMP_OPTS --no-create-info \"\$MYSQL_DATABASE\" unit sandbox quest_set quest category_xp_weight schema_migrations'"
LATEST="docker exec $DB_CONTAINER sh -c 'mariadb -uroot -p\"\$MYSQL_ROOT_PASSWORD\" -N \"\$MYSQL_DATABASE\" -e \"SELECT CONCAT(COUNT(*), \\\" 개, 마지막 \\\", MAX(name)) FROM schema_migrations\"'"

run() { if [ -n "$SSH_ARGS" ]; then ssh -o BatchMode=yes $SSH_ARGS "$1"; else bash -c "$1"; fi; }

body="$(run "$CMD")"
latest="$(run "$LATEST")"

cat <<HEAD
-- 새 설치용 콘텐츠 스냅샷 (docs/specs/spec_seed_snapshot.md). scripts/seed-snapshot.sh 로 만든 파일이다. 손으로 고치지 않는다.
-- 담은 것: unit, sandbox, quest_set, quest, category_xp_weight 의 모든 행과 schema_migrations(이 시점까지 적용된 마이그레이션 ${latest}).
-- 새 DB 에서 scripts/migrate.sh 를 실행하면 이 기록 뒤에 추가된 마이그레이션만 적용된다.
CREATE TABLE IF NOT EXISTS schema_migrations (name VARCHAR(200) PRIMARY KEY, applied_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP);
HEAD
printf '%s\n' "$body"
