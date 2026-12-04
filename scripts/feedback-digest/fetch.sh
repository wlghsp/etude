#!/usr/bin/env bash
# Feedback digest 워크플로를 실행하고 로그에서 feedback.json 을 꺼낸다 (docs/ops/guide_feedback_digest.md).
#   사용법: bash scripts/feedback-digest/fetch.sh <저장 경로> [ref, 기본 master]
# gh api(REST)만 쓴다. 읽기 전용 조회 결과를 파일로 저장하고 건수만 출력한다.
set -euo pipefail
OUT="${1:?저장 경로를 입력하세요}"
REF="${2:-master}"
REPO=wlghsp/etude
WF=feedback-digest.yml

SINCE=$(date -u +%Y-%m-%dT%H:%M:%SZ)
gh api -X POST "repos/$REPO/actions/workflows/$WF/dispatches" -f ref="$REF"

# 방금 실행한 run 을 찾는다 (dispatch 는 run id 를 돌려주지 않는다)
RUN=""
for _ in $(seq 30); do
  RUN=$(gh api "repos/$REPO/actions/workflows/$WF/runs?event=workflow_dispatch&per_page=5" \
    --jq "[.workflow_runs[] | select(.created_at >= \"$SINCE\")] | last | .id // empty")
  [ -n "$RUN" ] && break
  sleep 5
done
[ -n "$RUN" ] || { echo "실행된 run 을 찾지 못했습니다" >&2; exit 1; }

for _ in $(seq 60); do
  STATUS=$(gh api "repos/$REPO/actions/runs/$RUN" --jq '.status + " " + (.conclusion // "")')
  case "$STATUS" in completed*) break;; esac
  sleep 5
done
case "$STATUS" in "completed success") ;; *) echo "run $RUN 실패 또는 시간 초과: $STATUS" >&2; exit 1;; esac

JOB=$(gh api "repos/$REPO/actions/runs/$RUN/jobs" --jq '.jobs[0].id')
gh api "repos/$REPO/actions/jobs/$JOB/logs" \
  | sed -n '/FEEDBACK_B64_BEGIN/,/FEEDBACK_B64_END/p' \
  | grep -v 'FEEDBACK_B64_' | grep -v '##\[' | cut -d' ' -f2- | tr -d '\r' \
  | base64 -d | gunzip > "$OUT"
jq -e 'type == "array"' "$OUT" > /dev/null
echo "run $RUN: 피드백 $(jq length "$OUT")건 → $OUT"
