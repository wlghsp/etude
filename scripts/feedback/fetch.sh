#!/usr/bin/env bash
# 운영 DB 에서 새 피드백을 읽어 온다 (읽기 전용: SELECT 만 한다).
# 피드백 처리 루프(docs/ops/guide_feedback_loop.md)의 첫 단계에서 쓴다.
#
# 사용: scripts/feedback/fetch.sh [마지막으로 처리한 피드백 id]
#   id 를 주지 않으면 docs/ops/feedback_log.md 의 "마지막 처리 id" 줄에서 읽는다.
#
# 서버 주소는 저장소에 적지 않는다. 환경 변수로 준다 (예: ~/.zshrc):
#   export ETUDE_SSH=ubuntu@<서버>            # 필수
#   export ETUDE_SSH_KEY=~/.ssh/etude_oci     # 선택
#
# 출력: 피드백 한 건에 한 덩어리. 작성자는 이름 대신 user_id 만 낸다(기록 문서에 개인 이름을 남기지 않기 위해).
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
LOG="$ROOT/docs/ops/feedback_log.md"

since="${1:-}"
if [ -z "$since" ]; then
  since=$(sed -n 's/^- 마지막 처리 id: *\([0-9][0-9]*\).*/\1/p' "$LOG" | head -1)
fi
case "$since" in ''|*[!0-9]*) echo "마지막 처리 id 를 알 수 없습니다: '$since'" >&2; exit 2 ;; esac

: "${ETUDE_SSH:?ETUDE_SSH 환경 변수(예: ubuntu@서버)를 설정하세요}"
ssh_opts=(-o ConnectTimeout=15 -o BatchMode=yes)
[ -n "${ETUDE_SSH_KEY:-}" ] && ssh_opts+=(-i "${ETUDE_SSH_KEY/#\~/$HOME}")

# --batch 출력은 값 안의 줄바꿈·탭·역슬래시를 \n·\t·\\ 로 바꿔 한 줄에 담는다. id 는 숫자 검사를 거쳤으므로 쿼리에 그대로 넣는다.
sql="SELECT f.id, DATE_FORMAT(f.created_at, '%Y-%m-%d %H:%i'), IFNULL(f.user_id, ''), IFNULL(f.page, ''),
  IFNULL(f.quest_set_id, ''), IFNULL(qs.title, ''), IFNULL(f.quest_id, ''), IFNULL(q.title, ''),
  (SELECT COUNT(*) FROM feedback_attachment a WHERE a.feedback_id = f.id),
  f.body
FROM feedback f
LEFT JOIN quest_set qs ON f.quest_set_id = qs.id
LEFT JOIN quest q ON f.quest_id = q.id
WHERE f.id > $since
ORDER BY f.id"

# shellcheck disable=SC2029  # 쿼리는 로컬에서 만든다
ssh "${ssh_opts[@]}" "$ETUDE_SSH" "docker exec -i etude-db sh -c 'mariadb -uroot -p\"\$MYSQL_ROOT_PASSWORD\" \"\$MYSQL_DATABASE\" -N --batch'" <<<"$sql" |
awk -F'\t' '{
  printf "## 피드백 #%s (%s)\n", $1, $2
  printf "- 작성자 user_id: %s · 화면: %s\n", ($3 == "" ? "-" : $3), ($4 == "" ? "-" : $4)
  if ($5 != "") printf "- 세트: #%s %s\n", $5, $6
  if ($7 != "") printf "- 문제: #%s %s\n", $7, $8
  if ($9 > 0) printf "- 스크린샷: %s개 (관리자 화면에서 확인)\n", $9
  body = $10; gsub(/\\n/, "\n> ", body); gsub(/\\t/, "\t", body); gsub(/\\\\/, "\\", body)
  printf "\n> %s\n\n", body
  n++
} END { printf "새 피드백 %d건\n", n + 0 }'
