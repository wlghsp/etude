#!/usr/bin/env bash
# scripts/swap-frontend.sh 시험 (docs/specs/spec_deploy_less_downtime.md 수용 조건 3·5). 임시 폴더에서 돈다:
#   bash scripts/test_swap_frontend.sh
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
fail() { echo "FAIL: $*"; exit 1; }
old_time() { touch -t 202001010000 "$@"; }

# 빌드 폴더 하나를 만든다: build <폴더> <조각 이름>
build() { mkdir -p "$1/assets"; echo "<script src=\"/assets/$2\">" > "$1/index.html"; echo "$2" > "$1/assets/$2"; echo icon > "$1/favicon.svg"; }

# 1) 정상 교체: 새 조각·index 게시, 직전 배포 조각은 오래돼도 남고, 그 전 배포의 오래된 조각은 지운다
t="$(mktemp -d)"
build "$t/b1" v1.js; bash "$here/swap-frontend.sh" "$t/b1" "$t/dist" >/dev/null
build "$t/b2" v2.js; bash "$here/swap-frontend.sh" "$t/b2" "$t/dist" >/dev/null
old_time "$t/dist/assets/v1.js" "$t/dist/assets/v2.js"   # 둘 다 오래 서빙한 경우
inode_before=$(ls -di "$t/dist" | awk '{print $1}')
build "$t/b3" v3.js; bash "$here/swap-frontend.sh" "$t/b3" "$t/dist" >/dev/null
grep -q v3.js "$t/dist/index.html" || fail "index.html 이 새 것으로 바뀌지 않았다"
[ -f "$t/dist/assets/v3.js" ] || fail "새 조각 파일이 없다"
[ -f "$t/dist/assets/v2.js" ] || fail "직전 배포의 조각이 오래됐다고 지워졌다"
[ ! -e "$t/dist/assets/v1.js" ] || fail "그 전 배포의 오래된 조각이 남았다"
[ "$(ls -di "$t/dist" | awk '{print $1}')" = "$inode_before" ] || fail "dist 폴더가 바뀌었다 (nginx 바인드 마운트가 예전 폴더를 본다)"
[ ! -e "$t/b3" ] || fail "임시 폴더가 남았다"
ls -A "$t/dist" | grep -q tmp-swap && fail "임시 파일이 남았다"
rm -rf "$t"

# 2) 조각 복사가 실패하면 예전 index.html 이 그대로이고 실패로 끝난다
t="$(mktemp -d)"
build "$t/b1" v1.js; bash "$here/swap-frontend.sh" "$t/b1" "$t/dist" >/dev/null
build "$t/b2" v2.js; chmod 000 "$t/b2/assets/v2.js"
if bash "$here/swap-frontend.sh" "$t/b2" "$t/dist" >/dev/null 2>&1; then fail "조각 복사가 실패했는데 성공으로 끝났다"; fi
grep -q v1.js "$t/dist/index.html" || fail "조각 복사 실패 뒤 index.html 이 바뀌었다"
chmod 644 "$t/b2/assets/v2.js"; rm -rf "$t"

# 3) index.html 복사가 실패하면 실패로 끝나고 예전 index.html 이 그대로다
t="$(mktemp -d)"
build "$t/b1" v1.js; bash "$here/swap-frontend.sh" "$t/b1" "$t/dist" >/dev/null
build "$t/b2" v2.js; chmod 000 "$t/b2/index.html"
if bash "$here/swap-frontend.sh" "$t/b2" "$t/dist" >/dev/null 2>&1; then fail "index.html 복사가 실패했는데 성공으로 끝났다"; fi
grep -q v1.js "$t/dist/index.html" || fail "index.html 복사 실패 뒤 예전 index.html 이 사라졌다"
[ -e "$t/b2" ] || fail "실패했는데 빌드 폴더를 지웠다"
chmod 644 "$t/b2/index.html"; rm -rf "$t"
# 4) 첫 적용: 목록 없이 이미 서빙 중인 조각은 직전 배포로 보고 남긴다
t="$(mktemp -d)"
mkdir -p "$t/dist/assets"; echo '<script src="/assets/v0.js">' > "$t/dist/index.html"; echo v0 > "$t/dist/assets/v0.js"; old_time "$t/dist/assets/v0.js"
build "$t/b1" v1.js; bash "$here/swap-frontend.sh" "$t/b1" "$t/dist" >/dev/null
[ -f "$t/dist/assets/v0.js" ] || fail "첫 적용에서 서빙 중이던 조각을 지웠다"
rm -rf "$t"

# 5) 같은 빌드를 다시 게시(재시도)해도 직전 배포 목록이 밀려나지 않는다
t="$(mktemp -d)"
build "$t/b1" v1.js; bash "$here/swap-frontend.sh" "$t/b1" "$t/dist" >/dev/null
build "$t/b2" v2.js; bash "$here/swap-frontend.sh" "$t/b2" "$t/dist" >/dev/null
old_time "$t/dist/assets/v1.js"
build "$t/b2" v2.js; bash "$here/swap-frontend.sh" "$t/b2" "$t/dist" >/dev/null
[ -f "$t/dist/assets/v1.js" ] || fail "같은 빌드를 다시 게시했더니 직전 배포 조각이 지워졌다"
rm -rf "$t"

# 6) 새 빌드의 파일 목록을 못 읽으면 실패로 끝나고 예전 index.html 이 그대로다
t="$(mktemp -d)"
build "$t/b1" v1.js; bash "$here/swap-frontend.sh" "$t/b1" "$t/dist" >/dev/null
build "$t/b2" v2.js; mkdir -p "$t/b2/assets/sub"; echo x > "$t/b2/assets/sub/x.js"; chmod 000 "$t/b2/assets/sub"
if bash "$here/swap-frontend.sh" "$t/b2" "$t/dist" >/dev/null 2>&1; then fail "목록을 못 읽었는데 성공으로 끝났다"; fi
grep -q v1.js "$t/dist/index.html" || fail "목록 실패 뒤 index.html 이 바뀌었다"
chmod 755 "$t/b2/assets/sub"; rm -rf "$t"
# 7) 목록 갱신이 중간에 실패한 뒤 같은 빌드를 재시도해도 직전 배포 조각이 남는다
t="$(mktemp -d)"
build "$t/b1" v1.js; bash "$here/swap-frontend.sh" "$t/b1" "$t/dist" >/dev/null
build "$t/b2" v2.js; chmod 555 "$t/.dist-assets"
if bash "$here/swap-frontend.sh" "$t/b2" "$t/dist" >/dev/null 2>&1; then fail "목록을 못 썼는데 성공으로 끝났다"; fi
chmod 755 "$t/.dist-assets"; old_time "$t/dist/assets/v1.js"
bash "$here/swap-frontend.sh" "$t/b2" "$t/dist" >/dev/null
[ -f "$t/dist/assets/v1.js" ] || fail "목록 갱신 실패 뒤 재시도에서 직전 배포 조각이 지워졌다"
rm -rf "$t"

# 8) 보존 목록을 못 읽으면 정리를 멈추고 아무 조각도 지우지 않는다
t="$(mktemp -d)"
build "$t/b1" v1.js; bash "$here/swap-frontend.sh" "$t/b1" "$t/dist" >/dev/null
build "$t/b2" v2.js; bash "$here/swap-frontend.sh" "$t/b2" "$t/dist" >/dev/null
echo x > "$t/dist/assets/stray.js"; old_time "$t/dist/assets/v1.js" "$t/dist/assets/stray.js"
build "$t/b3" v3.js; chmod 000 "$t/.dist-assets/current"
if bash "$here/swap-frontend.sh" "$t/b3" "$t/dist" >/dev/null 2>&1; then fail "보존 목록을 못 읽었는데 성공으로 끝났다"; fi
[ -f "$t/dist/assets/v1.js" ] && [ -f "$t/dist/assets/stray.js" ] || fail "보존 목록을 못 읽었는데 조각을 지웠다"
chmod 644 "$t/.dist-assets/current"; rm -rf "$t"
echo ok
