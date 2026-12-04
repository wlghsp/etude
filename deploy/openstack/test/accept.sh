#!/usr/bin/env bash
# OpenStack 제어부 수용 조건 점검 (docs/specs/spec_openstack_lab.md 조건 1, 2, 3, 4, 6, 9 의 잠금 항목).
# 제어부가 떠 있어야 한다: 로컬은 scripts/openstack-dev-up.sh, 운영 배포(프로젝트 etude-os)로 띄웠으면 --prod. 조건 4(메모리)는 기동 5분 뒤에 돌려야 의미가 있다.
# 학습자 자리는 etude-openstack 이미지로 실습망(etude-sandbox)에 붙인 컨테이너다(학습자 이미지는 조각 2).
set -uo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../../.." && pwd)"
HERE="$ROOT/deploy/openstack/test"
# --prod: 운영 배포(프로젝트 etude-os, deploy.yml)로 띄운 제어부를 점검한다. compute 를 다시 만드는 항목(1-2)이 있어 학습자가 없을 때만 쓴다
case "${1:-}" in ""|--prod) ;; *) echo "사용법: accept.sh [--prod]" >&2; exit 64 ;; esac
if [ "${1:-}" = "--prod" ]; then
  COMPOSE=(docker compose -f "$ROOT/deploy/openstack/compose.yml" --env-file "$ROOT/deploy/openstack/public.env" -p etude-os --profile openstack)
else
  COMPOSE=(docker compose -f "$ROOT/backend/docker-compose.yml" --profile openstack)
fi
IMG=etude-openstack
NET=etude-sandbox
# 게이트웨이 주소·포트는 public.env 한 곳에서 읽는다
set -a; . "$ROOT/deploy/openstack/public.env"; set +a
GW="$OS_PUBLIC_HOST"
TMP="$(mktemp -d)"
SESSIONS=()
# 중간에 실패해도 만든 검증 세션을 지운다 (명령 치환 안에서는 배열에 더해지지 않으므로 이름을 만든 자리에서 더한다)
cleanup() { for n in ${SESSIONS[@]+"${SESSIONS[@]}"}; do session delete "$n" >/dev/null 2>&1; done; rm -rf "$TMP"; }
trap cleanup EXIT

FAIL=0
pass() { echo "PASS $*"; }
need() { [ -n "$2" ] || { fail "$1 (값이 비어 시험할 수 없음)"; return 1; }; }
# 학습자 자리에서 실패해야 하는 명령: 거부(403/404/권한 문구)로 실패했을 때만 통과
denied() { # 라벨 <clouds> <명령...>
  local label=$1 cf=$2; shift 2
  if as "$cf" "$@" > "$TMP/deny.out" 2>&1; then fail "$label 성공해 버림"; return; fi
  grep -qiE "403|404|Forbidden|not authorized|doesn't allow|No (Server|Network|Image) found|Not ?Found|could not be found" "$TMP/deny.out" \
    && pass "$label 거부" || { fail "$label 다른 이유로 실패: $(tail -1 "$TMP/deny.out")"; }
}
# 관리자 DB 행 수 (쿼터·키페어처럼 API 로 확인하기 어려운 것)
dbcount() { docker exec etude-os-db sh -c 'mariadb -N -uroot -p"$OS_DB_PASSWORD" -e "$0"' "$1" 2>/dev/null | tr -d ' '; }
fail() { echo "FAIL $*"; FAIL=1; }

session() { docker exec etude-os-admin etude-os-session "$@"; }
adm() { docker exec etude-os-admin sh -c 'export OS_PASSWORD="$OS_ADMIN_PASSWORD"; exec openstack "$@"' sh "$@" 2>/dev/null; }
newname() { echo "etude-v-$(od -An -N4 -tx1 /dev/urandom | tr -d ' \n')"; }

# create 결과(JSON 한 줄)를 clouds.yaml 로 쓴다. JSON 은 YAML 이기도 하다.
make_clouds() { # 이름 → 파일 경로
  local name=$1 out="$TMP/$1.yaml"
  session create "$name" | python3 -c 'import json,sys; print(json.dumps({"clouds": {"etude": json.load(sys.stdin)["cloud"]}}))' > "$out" || return 1
  echo "$out"
}
# 학습자 자리에서 명령 실행: as <clouds.yaml> <명령...>
as() {
  local cf=$1; shift
  docker run --rm --network "$NET" -e OS_CLOUD=etude -v "$cf:/root/.config/openstack/clouds.yaml:ro" -v "$HERE:/t:ro" "$IMG" "$@"
}

echo "== 조건 1: 초기화를 다시 돌려도 같은 상태"
counts() { for r in endpoint flavor image network; do adm $r list -f value -c ID | wc -l | tr -d ' '; done | paste -sd, -; }
BEFORE=$(counts)
"${COMPOSE[@]}" run --rm -T etude-os-db-sync >"$TMP/dbsync.log" 2>&1 && "${COMPOSE[@]}" run --rm -T etude-os-register >"$TMP/reg.log" 2>&1 \
  && AFTER=$(counts) && [ "$BEFORE" = "$AFTER" ] && [ "$BEFORE" != "0,0,0,0" ] \
  && pass "1 다시 돌림 (endpoint,flavor,image,network = $AFTER)" || { fail "1 (전 $BEFORE, 후 ${AFTER:-실패})"; tail -5 "$TMP/dbsync.log" "$TMP/reg.log"; }

echo "== 조건 1-2: compute 를 다시 만들어도(재배포·재시작) 뜬다"
"${COMPOSE[@]}" up -d --force-recreate --no-deps etude-os-nova-compute >"$TMP/recreate.log" 2>&1
UP=""; for i in $(seq 1 45); do
  sleep 2
  docker inspect -f '{{.State.Restarting}}' etude-os-nova-compute 2>/dev/null | grep -q false || continue
  adm compute service list --service nova-compute -f value -c State 2>/dev/null | grep -qx up && { UP=1; break; }
done
[ -n "$UP" ] && [ "$(docker inspect -f '{{.RestartCount}}' etude-os-nova-compute)" = 0 ] && pass "1-2 compute 재생성 뒤 up" || fail "1-2 compute 가 다시 뜨지 않음 ($(docker logs --tail 3 etude-os-nova-compute 2>&1 | tail -1 | cut -c1-160))"

echo "== 이름 검사"
if session create "bad-name" >/dev/null 2>&1 || session create "etude-x-12345678" >/dev/null 2>&1; then fail "5 잘못된 이름을 받았다"; else pass "5 잘못된 이름 거부"; fi

echo "== 조건 2: 학습자 시나리오 (실습망, public 끝점만)"
A=$(newname); SESSIONS+=("$A"); CA=$(make_clouds "$A") || fail "2 발급 실패"
if [ -n "${CA:-}" ]; then
  as "$CA" sh /t/learner.sh > "$TMP/learner.out" 2>&1
  cat "$TMP/learner.out"
  for k in keypair net subnet router gw iface sgrule vm1 stop fip fipadd vm2 vm3 vm4 vm5 cleanup; do
    grep -q "^OK:$k " "$TMP/learner.out" || grep -q "^OK:$k$" "$TMP/learner.out" || fail "2 단계 $k"
  done
  grep -q "^OK:vm1status SHUTOFF" "$TMP/learner.out" || fail "2 정지 상태"
  grep -q "^OK:vm1 ACTIVE" "$TMP/learner.out" || fail "2 ACTIVE"
  grep -q "^ERR:vm6 .*Quota exceeded.*instances" "$TMP/learner.out" || fail "2 쿼터 초과"
  grep -q "^ERR:services .*\(403\|Policy doesn't allow\)" "$TMP/learner.out" || fail "2 compute service list 403"
  grep -q "^ERR:users .*\(403\|not authorized\)" "$TMP/learner.out" || fail "2 user list 403"
  [ $FAIL = 0 ] && pass "2 학습자 시나리오"
fi

echo "== 조건 3: 실습망에서 닿는 곳과 닿지 않는 곳"
probe() { # 호스트 포트 → open/closed
  docker run --rm --network "$NET" "$IMG" python3 -c '
import socket,sys
s=socket.socket(); s.settimeout(3)
try: s.connect((sys.argv[1], int(sys.argv[2]))); print("open")
except Exception: print("closed")' "$1" "$2"
}
for p in "$OS_PORT_KEYSTONE" "$OS_PORT_NOVA" "$OS_PORT_GLANCE" "$OS_PORT_NEUTRON"; do
  [ "$(probe "$GW" "$p")" = open ] && pass "3 $GW:$p 열림" || fail "3 $GW:$p 이 닿지 않음"
done
# os-* 가 여는 포트는 공개 API 네 개뿐이어야 한다
PUBLISHED=$(docker ps --filter name=etude-os- --format '{{.Ports}}' | tr ',' '\n' | grep -o '[0-9.]*:[0-9]*->' | sort | paste -sd' ' -)
EXPECT=$(for p in "$OS_PORT_KEYSTONE" "$OS_PORT_NOVA" "$OS_PORT_GLANCE" "$OS_PORT_NEUTRON"; do echo "$GW:$p->"; done | sort | paste -sd' ' -)
[ "$PUBLISHED" = "$EXPECT" ] && pass "3 os-* 게시 포트는 공개 API 네 개뿐" || fail "3 os-* 게시 포트: $PUBLISHED"
for p in 3306 5672 8778; do
  # 로컬 개발 DB(etude-db)는 0.0.0.0:3306 에 열려 있어 이 확인에서 뺀다(운영은 127.0.0.1)
  [ $p = 3306 ] && docker ps --format '{{.Names}}' | grep -qx etude-db && { echo "SKIP 3 $GW:3306 (로컬 etude-db 가 열고 있음)"; continue; }
  [ "$(probe "$GW" "$p")" = closed ] && pass "3 $GW:$p 막힘" || fail "3 $GW:$p 이 열려 있음"
done
for c in etude-os-db:3306 etude-os-mq:5672 etude-os-placement:8778 etude-os-keystone:5000 etude-os-neutron:9696; do
  name=${c%%:*}; port=${c##*:}
  for ip in $(docker inspect -f '{{range .NetworkSettings.Networks}}{{.IPAddress}} {{end}}' "$name"); do
    [ "$(probe "$ip" "$port")" = closed ] && pass "3 $name($ip:$port) 막힘" || fail "3 $name($ip:$port) 에 닿음"
  done
done
if docker ps --format '{{.Names}}' | grep -qx etude-mirror; then
  [ "$(probe "$GW" 5000)" = open ] && pass "3 미러 $GW:5000 그대로" || fail "3 미러 $GW:5000 이 닿지 않음"
else
  echo "SKIP 3 미러가 떠 있지 않아 $GW:5000 은 확인하지 않음"
fi

echo "== 조건 4: 메모리 (기동 5분 뒤에만 판정)"
STARTED=$(docker inspect -f '{{.State.StartedAt}}' etude-os-keystone | python3 -c 'import sys,datetime; t=sys.stdin.read().strip()[:26].rstrip("Z"); print(int((datetime.datetime.utcnow()-datetime.datetime.fromisoformat(t)).total_seconds()))')
MEM=$(docker stats --no-stream --format '{{.Name}} {{.MemUsage}}' | awk '$1 ~ /^etude-os-/ {v=$2; if (v ~ /GiB/) {sub("GiB","",v); s+=v*1024} else if (v ~ /MiB/) {sub("MiB","",v); s+=v} else if (v ~ /KiB/) {sub("KiB","",v); s+=v/1024}} END {printf "%d", s}')
if [ "$STARTED" -lt 300 ]; then echo "SKIP 4 기동 ${STARTED}초째라 판정하지 않음 (지금 ${MEM}MiB)"
else [ "$MEM" -le 2048 ] && pass "4 메모리 ${MEM}MiB (기동 ${STARTED}초)" || fail "4 메모리 ${MEM}MiB (> 2048)"; fi

echo "== 조건 6: 학습자끼리 격리와 정리"
B=$(newname); SESSIONS+=("$B"); CB=$(make_clouds "$B") || fail "6 B 발급 실패"
if [ -n "${CB:-}" ] && [ -n "${CA:-}" ]; then
  AID=$(adm project show "$A" -f value -c id); BID=$(adm project show "$B" -f value -c id)
  AUID=$(adm user show "$A" -f value -c id)
  need "6 A 프로젝트 ID" "$AID" && need "6 B 프로젝트 ID" "$BID" && need "6 A 사용자 ID" "$AUID" || exit 1

  # 쿼터가 명세 값으로 들어갔는지 (SDK 가 키를 조용히 무시하지 않았는지)
  Q=$(adm quota show "$AID" -f json | python3 -c 'import json,sys; d={r["Resource"]: r["Limit"] for r in json.load(sys.stdin)}; print(",".join(str(d.get(k)) for k in ["instances","cores","ram","key-pairs","networks","subnets","routers","ports","floating_ips","security_groups","security_group_rules","server-groups"]))')
  [ "$Q" = "5,5,2560,5,3,3,2,20,2,5,30,2" ] && pass "6 쿼터 값 ($Q)" || fail "6 쿼터 값이 다름: $Q"

  as "$CB" sh -c 'openstack network create bnet >/dev/null && openstack subnet create --network bnet --subnet-range 10.9.0.0/24 bsub >/dev/null && openstack server create --flavor m1.tiny --image cirros --network bnet --wait bvm >/dev/null && head -c 65536 /dev/zero > /tmp/b.img && openstack image create --disk-format raw --container-format bare --file /tmp/b.img bimg >/dev/null && echo ok' > "$TMP/b.out" 2>&1
  grep -qx ok "$TMP/b.out" || { fail "6 B 준비"; cat "$TMP/b.out"; }
  BVM=$(adm server list --all-projects --project "$BID" --name '^bvm$' -f value -c ID | head -1)
  BNET=$(adm network list --project "$BID" --name bnet -f value -c ID | head -1)
  BIMG=$(adm image list --property owner="$BID" --name bimg -f value -c ID | head -1)
  need "6 B 서버 ID" "$BVM" && need "6 B 네트워크 ID" "$BNET" && need "6 B 이미지 ID" "$BIMG" || exit 1
  for cmd in "server show $BVM" "server stop $BVM" "server delete $BVM" "network show $BNET" "network delete $BNET" "image show $BIMG"; do
    denied "6 A 의 '$cmd'" "$CA" openstack $cmd
  done
  # image delete: Glance 는 남의 이미지를 404 로 숨기는데, OSC 가 이름 검색으로 넘어가 엉뚱한 문구를 낸다. 실패했고 이미지가 남았는지로 본다.
  if as "$CA" openstack image delete "$BIMG" >/dev/null 2>&1; then fail "6 A 의 'image delete' 성공해 버림"
  else [ -n "$(adm image show "$BIMG" -f value -c id)" ] && pass "6 A 의 'image delete' 거부(이미지 그대로)" || fail "6 A 의 'image delete' 뒤 이미지가 사라짐"; fi

  # community 이미지: 같은 명령을 --private 로 하면 성공해야 한다(양성 대조)
  if as "$CA" sh -c 'head -c 65536 /dev/zero > /tmp/p.img && openstack image create --private --disk-format raw --container-format bare --file /tmp/p.img pimg >/dev/null'; then
    as "$CA" openstack image delete pimg >/dev/null 2>&1 && pass "6 양성 대조: 자기 이미지 삭제" || fail "6 자기 이미지를 지우지 못함"
    denied "6 community 이미지" "$CA" sh -c 'head -c 65536 /dev/zero > /tmp/c.img && openstack image create --community --disk-format raw --container-format bare --file /tmp/c.img cimg'
  else fail "6 양성 대조(private 이미지) 실패"; fi
  # web-download: 같은 이미지에 glance-direct 는 되는지 먼저 본 뒤, web-download 가 허용 목록에 없는지 확인
  METHODS=$(as "$CA" sh -c 'openstack versions show --service image >/dev/null 2>&1; python3 -c "
import openstack; c=openstack.connect(cloud=\"etude\"); print(\",\".join(c.image.get_import_info().import_methods[\"value\"]))"' 2>/dev/null)
  need "6 가져오기 방법 목록" "$METHODS" && { [ "$METHODS" = "glance-direct" ] && pass "6 가져오기 방법은 glance-direct 뿐" || fail "6 가져오기 방법: $METHODS"; }

  # A 가 보호된 이미지와 키페어를 가진 채로, 서버 생성 중에 세션을 끝낸다
  as "$CA" sh -c 'head -c 65536 /dev/zero > /tmp/a.img && openstack image create --protected --disk-format raw --container-format bare --file /tmp/a.img aimg >/dev/null && openstack keypair create ak >/dev/null && openstack network create anet >/dev/null && openstack subnet create --network anet --subnet-range 10.8.0.0/24 asub >/dev/null' || fail "6 A 준비"
  as "$CA" openstack server create --flavor m1.tiny --image cirros --network anet --wait aw >/dev/null 2>&1 &
  RUNNER=$!
  for _ in $(seq 1 30); do [ "$(adm server list --all-projects --project "$AID" -f value -c Status | head -1)" = BUILD ] && break; sleep 1; done
  st=$(adm server list --all-projects --project "$AID" -f value -c Status | head -1)
  [ "$st" = BUILD ] && pass "6 서버 생성 중(BUILD)에 정리 시작" || echo "SKIP 6 BUILD 를 잡지 못함(상태 '${st}'), 그래도 정리 진행"
  session delete "$A" > "$TMP/delA.out" 2>&1 && pass "6 A 정리" || { fail "6 A 정리 실패"; cat "$TMP/delA.out"; }
  wait $RUNNER 2>/dev/null
  sleep 3
  left=""
  for r in "server list --all-projects --project $AID" "port list --project $AID" "network list --project $AID" "router list --project $AID" "floating ip list --project $AID" "image list --property owner=$AID"; do
    n=$(adm $r -f value -c ID | wc -l | tr -d ' '); [ "$n" = 0 ] || left="$left [$r]=$n"
  done
  # 보안그룹은 project 로 걸러 조회하면 Neutron 이 default 를 다시 만든다. 전체를 받아 거른다.
  n=$(adm security group list -f value -c Project | grep -c "$AID"); [ "$n" = 0 ] || left="$left [security group]=$n"
  for q in "nova_api.quotas WHERE project_id='$AID'" "neutron.quotas WHERE project_id='$AID'" "nova_api.key_pairs WHERE user_id='$AUID'" "glance.images WHERE owner='$AID' AND deleted=0"; do
    n=$(dbcount "SELECT COUNT(*) FROM $q"); [ "$n" = 0 ] || left="$left [$q]=${n:-조회실패}"
  done
  [ -z "$left" ] && pass "6 A 자원·쿼터·키페어·이미지 0" || fail "6 A 가 남음:$left"
  [ "$(dbcount "SELECT COUNT(*) FROM keystone.project WHERE id='$AID'")" = 0 ] && pass "6 A 프로젝트 삭제" || fail "6 A 프로젝트가 남음"
  [ "$(dbcount "SELECT COUNT(*) FROM keystone.user WHERE id='$AUID'")" = 0 ] && pass "6 A 사용자 삭제" || fail "6 A 사용자가 남음"
  session delete "$A" >/dev/null 2>&1 && pass "6 두 번째 delete 성공" || fail "6 두 번째 delete 실패"

  # A 정리가 B 를 건드리지 않았는지
  [ "$(adm server show "$BVM" -f value -c status)" = ACTIVE ] && [ -n "$(adm network show "$BNET" -f value -c id)" ] && [ -n "$(adm image show "$BIMG" -f value -c id)" ] \
    && pass "6 A 정리 뒤 B 자원 그대로" || fail "6 A 정리가 B 자원을 건드림"
  session delete "$B" >/dev/null 2>&1 || fail "6 B 정리 실패"
  [ -z "$(adm server show "$BVM" -f value -c id)" ] && [ -z "$(adm image show "$BIMG" -f value -c id)" ] && pass "6 B 정리 확인" || fail "6 B 정리 뒤 남음"
fi

echo "== 이름이 겹치면 기존 세션을 지우지 않는다"
D=$(newname); SESSIONS+=("$D"); CD=$(make_clouds "$D") || fail "이름 겹침 준비"
if session create "$D" >/dev/null 2>&1; then fail "같은 이름 create 가 성공"; else
  [ -n "$(adm project show "$D" -f value -c id)" ] && pass "같은 이름 create 실패, 기존 세션 유지" || fail "같은 이름 create 가 기존 세션을 지움"; fi
if session create $'etude-v-abcdef12\n' >/dev/null 2>&1; then fail "줄바꿈 이름을 받음"; else pass "줄바꿈 이름 거부"; fi

echo "== 조건 9(일부): admin 에 틀린 비밀번호 15번 뒤에도 발급"
docker run --rm --network "$NET" "$IMG" python3 -c '
import json,sys,urllib.request
body=json.dumps({"auth":{"identity":{"methods":["password"],"password":{"user":{"name":"admin","domain":{"id":"default"},"password":"wrong"}}}}}).encode()
for _ in range(15):
    try: urllib.request.urlopen(urllib.request.Request(sys.argv[1]+"/v3/auth/tokens",data=body,headers={"Content-Type":"application/json"}),timeout=5)
    except Exception: pass' "http://$GW:$OS_PORT_KEYSTONE"
C=$(newname)
SESSIONS+=("$C")
if session create "$C" >/dev/null 2>&1; then pass "9 잠금 없음, 발급 성공"; else fail "9 틀린 비밀번호 뒤 발급 실패"; fi

echo
[ $FAIL = 0 ] && echo "ALL PASS" || echo "SOME FAILED"
exit $FAIL
