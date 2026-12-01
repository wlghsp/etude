#!/usr/bin/env bash
# 새 프런트 빌드를 nginx 가 서빙 중인 폴더로 끊김 없이 옮긴다 (docs/specs/spec_deploy_less_downtime.md).
#   scripts/swap-frontend.sh <새 빌드 폴더> <서빙 폴더>
# 서빙 폴더는 nginx 에 폴더째 바인드 마운트되어 있어 통째로 바꾸지 않고 안의 파일만 바꾼다.
# 새 조각 파일을 먼저 넣고 index.html 을 마지막에 이름 바꾸기로 넣는다. 하나라도 실패하면 index.html 을 바꾸기 전에 멈춘다.
# 조각 정리: 이번·직전 배포의 조각은 남기고, 그 밖의 조각 중 7일 지난 것만 지운다. 배포별 조각 목록은 서빙 폴더 옆에 둔다.
set -euo pipefail
next="$1"; live="$2"
[ -f "$next/index.html" ] || { echo "새 빌드에 index.html 이 없습니다: $next" >&2; exit 1; }
mkdir -p "$live"
manifest_dir="$(cd "$(dirname "$live")" && pwd)/.$(basename "$live")-assets"
mkdir -p "$manifest_dir"
work="$(mktemp -d)"; trap 'rm -rf "$work"' EXIT

# 0) 게시 전에 목록부터 만든다. 하나라도 못 읽으면 (set -e) 아무것도 바꾸지 않고 멈춘다
(cd "$next" && find . -type f ! -path ./index.html -print0) > "$work/files"
if [ -d "$next/assets" ]; then (cd "$next/assets" && find . -type f | sed 's#^\./##' | sort) > "$work/new-assets"; else : > "$work/new-assets"; fi
# 첫 적용: 목록이 없으면 지금 서빙 중인 조각을 직전 배포로 본다 (임시 파일에 다 쓴 뒤 이름 바꾸기)
if [ ! -f "$manifest_dir/current" ]; then
  if [ -d "$live/assets" ]; then (cd "$live/assets" && find . -type f | sed 's#^\./##' | sort) > "$manifest_dir/current.tmp"; else : > "$manifest_dir/current.tmp"; fi
  mv -f "$manifest_dir/current.tmp" "$manifest_dir/current"
fi
[ -f "$manifest_dir/prev" ] || { : > "$manifest_dir/prev.tmp"; mv -f "$manifest_dir/prev.tmp" "$manifest_dir/prev"; }
# 보존 목록을 지금 읽어 둔다 (못 읽으면 여기서 멈춘다: 게시 전)
cat "$manifest_dir/current" > "$work/cur"
cat "$manifest_dir/prev" > "$work/prev"

# 1) index.html 을 뺀 모든 파일 (assets 의 새 조각 포함). 예전 파일은 지우지 않는다
while IFS= read -r -d '' f; do
  mkdir -p "$live/$(dirname "$f")"
  cp -p "$next/$f" "$live/$f.tmp-swap"
  mv -f "$live/$f.tmp-swap" "$live/$f"
done < "$work/files"

# 2) index.html 은 마지막에 같은 폴더 안 이름 바꾸기로 (원자적)
cp "$next/index.html" "$live/index.html.tmp-swap"
mv -f "$live/index.html.tmp-swap" "$live/index.html"

# 3) 배포별 조각 목록 갱신. 같은 빌드를 다시 게시하면(재시도) 목록을 밀지 않는다.
#    각 목록은 임시 파일에 다 쓴 뒤 이름 바꾸기로 바꾼다. prev 를 먼저 바꾸므로 중간에 멈춰도 current 는 온전하고, 재시도가 다시 민다.
if ! cmp -s "$work/new-assets" "$work/cur"; then
  cp "$work/cur" "$manifest_dir/prev.tmp"; mv -f "$manifest_dir/prev.tmp" "$manifest_dir/prev"
  cp "$work/new-assets" "$manifest_dir/current.tmp"; mv -f "$manifest_dir/current.tmp" "$manifest_dir/current"
  cp "$work/cur" "$work/prev"
fi
sort -u "$work/new-assets" "$work/prev" > "$work/keep"

# 4) 이번·직전 배포에 없는 조각 중 7일 지난 것만 정리. 목록 확인이 오류면 지우지 않고 멈춘다
if [ -d "$live/assets" ]; then
  find "$live/assets" -type f -mtime +7 -print0 > "$work/old"
  while IFS= read -r -d '' f; do
    rel="${f#"$live/assets/"}"
    rc=0; grep -qxF -- "$rel" "$work/keep" || rc=$?
    case "$rc" in 0) ;; 1) rm -f "$f" ;; *) echo "보존 목록 확인 실패: 정리를 멈춥니다" >&2; exit 1 ;; esac
  done < "$work/old"
fi
rm -rf "$next"
echo "프런트 교체 완료: $(ls "$live/assets" 2>/dev/null | wc -l | tr -d ' ')개 조각 파일"
