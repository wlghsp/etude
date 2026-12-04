#!/usr/bin/env bash
# 로컬 OpenStack 실습 제어부 기동 (docs/specs/spec_openstack_lab.md). 운영은 배포가 올린다.
#
#   scripts/openstack-dev-up.sh          # 이미지 빌드 + 기동(이미 떠 있으면 바뀐 것만)
#   scripts/openstack-dev-up.sh --down   # 멈추고 지운다(데이터 볼륨 유지)
#   scripts/openstack-dev-up.sh --reset  # 데이터 볼륨까지 지운다(깨끗한 상태로)
#
# 사설 CA 가 필요한 빌드 환경(예: 프록시)은 PIP_CA=<CA 파일> 을 준다. 대기 메모리 약 1.5GB.
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
COMPOSE=(docker compose -f "$ROOT/backend/docker-compose.yml" --profile openstack)
ENV_FILE="$ROOT/deploy/.env.openstack"

# 같은 compose 의 개발 DB(db)는 건드리지 않고 etude-os-* 만 다룬다
os_services() { "${COMPOSE[@]}" config --services | grep '^etude-os-'; }
case "${1:-}" in
  --down) "${COMPOSE[@]}" rm -sf $(os_services); exit 0 ;;
  --reset)
    "${COMPOSE[@]}" rm -sfv $(os_services)
    # 이 compose 프로젝트의 OpenStack 볼륨만 지운다(다른 프로젝트의 같은 이름 볼륨은 건드리지 않는다)
    PROJECT=$("${COMPOSE[@]}" config | sed -n 's/^name: //p' | head -1)
    for v in etude-os-db-data etude-os-glance-images etude-os-keystone-keys etude-os-nova-state; do
      docker volume ls -q --filter "label=com.docker.compose.project=$PROJECT" --filter "label=com.docker.compose.volume=$v" | xargs -r docker volume rm
    done
    exit 0 ;;
  "") ;;
  *) sed -n '2,8p' "${BASH_SOURCE[0]}"; exit 1 ;;
esac

docker info >/dev/null 2>&1 || { echo "Docker 데몬에 연결할 수 없습니다." >&2; exit 1; }

# 공개 API 를 실습망 게이트웨이에 열므로 실습망이 먼저 있어야 한다
"$ROOT/scripts/sandbox-network.sh"

if [ ! -f "$ENV_FILE" ]; then
  ( umask 077
  { echo "# 로컬 OpenStack 비밀번호 (자동 생성, 커밋하지 않음)"
    for k in OS_ADMIN_PASSWORD OS_SERVICE_PASSWORD OS_DB_PASSWORD OS_MQ_PASSWORD; do
      echo "$k=$(LC_ALL=C tr -dc 'A-Za-z0-9' </dev/urandom | head -c 32)"
    done; } > "$ENV_FILE" )
  echo "비밀번호 파일을 만들었습니다: deploy/.env.openstack"
fi

echo "==> 이미지 빌드 (etude-openstack)"
SECRET=()
[ -n "${PIP_CA:-}" ] && SECRET=(--secret "id=pipca,src=$PIP_CA")
docker build -q ${SECRET[@]+"${SECRET[@]}"} -t etude-openstack "$ROOT/deploy/openstack" >/dev/null
# 학습자 이미지 (샌드박스 openstack)
docker build -q ${SECRET[@]+"${SECRET[@]}"} -f "$ROOT/deploy/openstack/Dockerfile.client" -t etude-openstack-client "$ROOT/deploy/openstack" >/dev/null

echo "==> 기동 (처음은 약 2분)"
"${COMPOSE[@]}" up -d --wait --wait-timeout 600 $(os_services)
echo "완료. 점검: deploy/openstack/test/accept.sh"
