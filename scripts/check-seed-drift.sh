#!/usr/bin/env bash
# 새 설치 시드 점검 (docs/specs/spec_seed_snapshot.md): backend/db/*.sql 시드만으로 만든 DB 가 기준 DB(기본: 로컬 etude)와 같은 콘텐츠인지 비교한다.
#   운영은 마이그레이션으로, 새 설치는 시드(스키마 + 콘텐츠 스냅샷)로 만들어진다. 단원·세트·문제·샌드박스는 열 단위로, 마이그레이션 기록은 이름만 비교한다.
#   사용법: scripts/check-seed-drift.sh [기준 DB 이름]      # 스냅샷을 뽑은 DB(보통 운영)와 같은 상태의 DB 를 기준으로 준다
# 로컬 DB 컨테이너(etude-db)에 실행마다 이름이 다른 임시 DB(seed_check_*)를 만들었다가, 이 실행이 만든 것만 지운다.
# 계정 시드(04_users.sql)는 실행하지 않는다.
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
DB_CONTAINER="${DB_CONTAINER:-etude-db}"
REF="${1:-etude}"
q() { docker exec -i "$DB_CONTAINER" sh -c 'mariadb -uroot -p"$MYSQL_ROOT_PASSWORD" -N --raw '"${1:-}"; }
DB="seed_check_$(date +%s)_$$"
CREATED=false
trap '$CREATED && echo "DROP DATABASE $DB;" | q >/dev/null 2>&1 || true' EXIT

echo "CREATE DATABASE $DB;" | q
CREATED=true
cd "$ROOT/backend/db"
for f in $(ls *.sql | LC_ALL=C sort); do
  [ "$f" = 04_users.sql ] && continue
  q "$DB" < "$f" || { echo "시드 실행 실패: $f"; exit 1; }
done

# 표 이름과 비교 키. 스냅샷은 문제 id 까지 운영과 같아야 하므로 quest 도 id 로 맞추고 세트·순서는 값으로 비교한다.
# 키와 값 모두 바이트 단위로 비교한다(대소문자를 무시하는 정렬 규칙에 가려지지 않게). 값은 NULL 끼리 같다.
# schema_migrations 는 적용 시각이 DB 마다 달라 이름만 비교한다.
fail=0
for spec in "unit:id" "quest_set:id" "quest:id" "sandbox:type" "category_xp_weight:category" "schema_migrations:name"; do
  t="${spec%%:*}"; keys="${spec#*:}"
  if [ "$t" != schema_migrations ]; then
    # 열 구성이 다르면 값 비교 전에 실패한다 (한쪽에만 있는 열은 값 비교에서 빠지므로)
    coldiff="$(echo "SELECT GROUP_CONCAT(CONCAT(table_schema, ' 에만: ', column_name)) FROM information_schema.columns c WHERE table_schema IN ('$REF','$DB') AND table_name='$t' AND NOT EXISTS (SELECT 1 FROM information_schema.columns o WHERE o.table_schema = IF(c.table_schema='$REF','$DB','$REF') AND o.table_name='$t' AND o.column_name=c.column_name);" | q)"
    if [ "$coldiff" != NULL ] && [ -n "$coldiff" ]; then fail=1; echo "[$t] 열 구성이 다름: $coldiff"; continue; fi
  fi
  [ "$t" = schema_migrations ] && cols="" || cols="$(echo "SELECT GROUP_CONCAT(column_name) FROM information_schema.columns WHERE table_schema='$REF' AND table_name='$t' AND column_name <> 'id' AND FIND_IN_SET(column_name, '$keys') = 0;" | q)"
  IFS=, read -ra K <<< "$keys"; IFS=, read -ra C <<< "$cols"
  on=""; same=""; diffcols=""; rk=""; fk=""
  for k in "${K[@]}"; do on="$on${on:+ AND }CAST(r.$k AS BINARY) = CAST(f.$k AS BINARY)"; rk="$rk${rk:+,}r.$k"; fk="$fk${fk:+,}f.$k"; done
  for c in ${C[@]+"${C[@]}"}; do eq="CAST(r.$c AS BINARY) <=> CAST(f.$c AS BINARY)"; same="$same${same:+ AND }$eq"; diffcols="$diffcols${diffcols:+,}IF($eq, NULL, '$c')"; done
  k1="${K[0]}"; same="${same:-1}"; diffcols="${diffcols:-NULL}"
  result="$(q <<SQL
SELECT CONCAT('기준에만: ', CONCAT_WS('/', $rk)) FROM $REF.$t r LEFT JOIN $DB.$t f ON $on WHERE f.$k1 IS NULL
UNION ALL SELECT CONCAT('시드에만: ', CONCAT_WS('/', $fk)) FROM $DB.$t f LEFT JOIN $REF.$t r ON $on WHERE r.$k1 IS NULL
UNION ALL SELECT CONCAT('값 다름: ', CONCAT_WS('/', $rk), ' (', CONCAT_WS(',', $diffcols), ')') FROM $REF.$t r JOIN $DB.$t f ON $on WHERE NOT ($same);
SQL
)"
  if [ -n "$result" ]; then
    fail=1
    echo "[$t] 어긋남 $(echo "$result" | wc -l | tr -d ' ')건"
    echo "$result" | head -"${SHOW:-20}" | sed 's/^/  /'
  else
    echo "[$t] 같음"
  fi
done

[ $fail -eq 0 ] && echo "시드 점검 통과: 시드만으로 만든 DB 가 $REF 와 같다" || { echo "시드 점검 실패"; exit 1; }
