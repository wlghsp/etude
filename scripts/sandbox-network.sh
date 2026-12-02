#!/usr/bin/env bash
# 로컬 개발용: 실습 컨테이너 전용 네트워크(etude-sandbox)를 만든다. 운영은 deploy/docker-compose.prod.yml 의 networks.sandbox 가 만든다(값은 그것과 같게 둔다). 컨테이너 간 통신(ICC)을 꺼서 학습자 컨테이너끼리 닿지 않게 한다.
# 이미 있으면 옵션과 주소 범위만 확인한다(두 번 돌려도 같다). 다르면 실패로 알린다: 실습 컨테이너가 붙어 있을 수 있어 자동으로 지우지 않는다.
# 명세: docs/specs/spec_sandbox_network_isolation.md
set -euo pipefail

# 주소 범위는 실습 내용(세트가 dind 안에 만드는 172.16~32, 10.0~99, 100.64 등)과 서버 경로(10.0.1.0/24, 172.17~19)에 없는 대역이다.
# 172.30 은 쓸 수 없다: 세트 498 이 dind 안에 172.30.0.0/24 브리지를 만들어 그 게이트웨이가 미러 주소와 겹친다.
NET=etude-sandbox
SUBNET=10.250.0.0/22
GATEWAY=10.250.0.1

if ! docker network inspect "$NET" >/dev/null 2>&1; then
  docker network create --driver bridge \
    --subnet "$SUBNET" --gateway "$GATEWAY" \
    -o com.docker.network.bridge.enable_icc=false \
    -o com.docker.network.bridge.enable_ip_masquerade=true \
    "$NET" >/dev/null
  echo "네트워크 $NET 을 만들었습니다 ($SUBNET, 컨테이너 간 통신 끔)"
fi

ICC=$(docker network inspect -f '{{index .Options "com.docker.network.bridge.enable_icc"}}' "$NET")
GOT_SUBNET=$(docker network inspect -f '{{range .IPAM.Config}}{{.Subnet}}{{end}}' "$NET")
GOT_GATEWAY=$(docker network inspect -f '{{range .IPAM.Config}}{{.Gateway}}{{end}}' "$NET")
DRIVER=$(docker network inspect -f '{{.Driver}}' "$NET")
INTERNAL=$(docker network inspect -f '{{.Internal}}' "$NET")   # true 면 인터넷이 막혀 apt·이미지 받기가 안 된다
MASQ=$(docker network inspect -f '{{index .Options "com.docker.network.bridge.enable_ip_masquerade"}}' "$NET")   # 비어 있으면 도커 기본값(켜짐). false 면 인터넷이 안 된다
if [ "$ICC" != "false" ] || [ "$GOT_SUBNET" != "$SUBNET" ] || [ "$GOT_GATEWAY" != "$GATEWAY" ] || [ "$DRIVER" != "bridge" ] || [ "$INTERNAL" != "false" ] || [ "$MASQ" = "false" ]; then
  echo "네트워크 $NET 의 설정이 다릅니다 (ICC=$ICC, 주소=$GOT_SUBNET, 게이트웨이=$GOT_GATEWAY, 드라이버=$DRIVER, internal=$INTERNAL, NAT=${MASQ:-기본})." >&2
  echo "붙은 컨테이너를 확인하고 지운 뒤 다시 실행하세요: docker network inspect $NET" >&2
  exit 1
fi
echo "네트워크 $NET 확인 (ICC 끔, $SUBNET)"
