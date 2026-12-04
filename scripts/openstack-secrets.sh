#!/usr/bin/env bash
# OpenStack 실습 비밀번호 파일 deploy/.env.openstack 을 만든다 (docs/specs/spec_openstack_lab.md 1절).
# 이미 있으면 아무것도 바꾸지 않는다. 값은 화면에 내지 않는다. 로컬(openstack-dev-up.sh)과 운영(운영 가이드)이 같이 쓴다.
#
#   scripts/openstack-secrets.sh
#
# DB root·RabbitMQ 비밀번호는 볼륨을 처음 만들 때만 적용된다. 파일을 지우고 다시 만들면 데이터 볼륨도 함께 지워야 한다.
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
ENV_FILE="$ROOT/deploy/.env.openstack"

if [ -f "$ENV_FILE" ]; then
  echo "이미 있습니다: deploy/.env.openstack (바꾸지 않음)"
  exit 0
fi
if [ -f "$ENV_FILE.off" ]; then
  # 끈 상태다. 새 비밀번호는 기존 데이터 볼륨(DB·RabbitMQ)과 맞지 않아 제어부가 뜨지 않는다
  echo "deploy/.env.openstack.off 가 있습니다. 새로 만들지 않습니다. 다시 켜려면: mv deploy/.env.openstack.off deploy/.env.openstack" >&2
  exit 1
fi
# 임시 파일에 다 쓴 뒤 옮긴다(중간에 끊겨 반쯤 쓰인 파일이 "켜짐"으로 읽히지 않게)
( umask 077
{ echo "# OpenStack 실습 비밀번호 (scripts/openstack-secrets.sh 가 만듦, 커밋하지 않음)"
  for k in OS_ADMIN_PASSWORD OS_SERVICE_PASSWORD OS_DB_PASSWORD OS_MQ_PASSWORD; do
    echo "$k=$(LC_ALL=C tr -dc 'A-Za-z0-9' </dev/urandom | head -c 32)"
  done; } > "$ENV_FILE.tmp" && mv "$ENV_FILE.tmp" "$ENV_FILE" )
echo "만들었습니다: deploy/.env.openstack (권한 600)"
