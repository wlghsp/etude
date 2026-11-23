#!/usr/bin/env bash
# 배포 전 점검: "마지막으로 성공한 배포 상태의 DB"에서 시작해, 이번에 새로 들어가는 마이그레이션을 이름순으로 적용해 본다.
#   (마이그레이션은 파일 이름순으로 실행되므로, 서로 의존하는 파일의 순서 실수를 서버에 가기 전에 잡는다.)
#   사용법: scripts/check-migrations.sh [기준 커밋]     # 기준을 생략하면 마지막으로 성공한 deploy 실행의 커밋 (gh 필요)
#   기준 커밋의 시드(스키마 + 콘텐츠 스냅샷)로 DB 를 만들고, 그 DB 의 schema_migrations 를 기준으로 migrate.sh 와 같은 방식으로 적용한다.
#     1) 기준 커밋에는 있지만 스냅샷 뒤에 생긴 마이그레이션(서버에는 이미 적용됨)을 기준 커밋의 내용으로 적용
#     2) 이번에 새로 들어가는 마이그레이션(작업 트리)을 적용
#   스냅샷이 없는 옛 커밋(2026-11-23 이전)은 기준으로 쓸 수 없다. 스냅샷이 들어간 커밋을 인자로 준다.
# 로컬 DB 컨테이너(etude-db)에 실행마다 이름이 다른 임시 DB(sim_srv_*)를 만들었다가, 이 실행이 만든 것만 지운다. 실제 데이터는 건드리지 않는다.
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"
DB_CONTAINER="${DB_CONTAINER:-etude-db}"
BASE="${1:-}"
if [ -z "$BASE" ]; then
  BASE="$(gh run list --workflow deploy.yml --status success --limit 1 --json headSha -q '.[0].headSha' 2>/dev/null || true)"
fi
[ -n "$BASE" ] || { echo "기준 커밋을 알 수 없습니다. 인자로 넘겨 주세요." >&2; exit 1; }
git cat-file -e "$BASE^{commit}" 2>/dev/null || { echo "커밋 $BASE 를 찾을 수 없습니다 (git fetch 필요?)." >&2; exit 1; }

SIM="sim_srv_$(date +%s)_$$"
sql() { docker exec -i "$DB_CONTAINER" sh -c 'mariadb -uroot -p"$MYSQL_ROOT_PASSWORD" '"${1:-}"' '"$SIM"; }
root_sql() { docker exec -i "$DB_CONTAINER" sh -c 'mariadb -uroot -p"$MYSQL_ROOT_PASSWORD"'; }
CREATED=false; LOG=""
trap '[ -n "$LOG" ] && rm -f "$LOG"; $CREATED && echo "DROP DATABASE $SIM;" | root_sql' EXIT

echo "기준(마지막 성공 배포): ${BASE:0:7}"
git cat-file -e "$BASE:backend/db/02_content_snapshot.sql" 2>/dev/null || { echo "기준 커밋 ${BASE:0:7} 에 콘텐츠 스냅샷 시드가 없습니다(2026-11-23 전환 이전 커밋). 스냅샷이 들어간 커밋을 인자로 주세요 (docs/specs/spec_seed_snapshot.md)." >&2; exit 1; }
# 같은 이름이 이미 있으면 CREATE 가 실패해 멈춘다 (다른 DB 를 지우지 않는다)
echo "CREATE DATABASE $SIM;" | root_sql
CREATED=true
# 기준 커밋의 시드 전체(계정 시드 제외)를 이름순으로. 지금 시드는 스키마 + 콘텐츠 스냅샷이다 (docs/specs/spec_seed_snapshot.md)
for f in $(git ls-tree --name-only "$BASE" backend/db/ | grep '\.sql$' | grep -v '04_users' | LC_ALL=C sort); do git show "$BASE:$f" | sql; done

LOG="$(mktemp)"
echo "SELECT name FROM schema_migrations;" | sql -N > "$LOG"
applied() { grep -qxF "$1" "$LOG"; }
apply() { echo "==> 적용($1): $2"; cat | sql; echo "INSERT INTO schema_migrations (name) VALUES ('$2');" | sql; echo "$2" >> "$LOG"; }

# 1) 서버 상태 재현: 기준 커밋의 마이그레이션 중 스냅샷 뒤에 생긴 것
for f in $(git ls-tree --name-only "$BASE" backend/db/migrations/ | grep '\.sql$' | LC_ALL=C sort); do
  name="$(basename "$f")"; applied "$name" && continue
  git show "$BASE:$f" | apply 기준 "$name"
done
# 2) 이번에 새로 들어가는 마이그레이션
new=0
for f in $(ls backend/db/migrations | grep '\.sql$' | LC_ALL=C sort); do
  applied "$f" && continue
  apply 신규 "$f" < "backend/db/migrations/$f"
  new=$((new + 1))
done
echo "OK: 새 마이그레이션 ${new}개가 이름순으로 문제없이 적용됩니다."
