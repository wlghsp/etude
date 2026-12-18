#!/usr/bin/env bash
# 로컬에서 콘텐츠 작성·점검 중 남은 테스트 컨테이너를 찾아 지운다.
# 계기: 에이전트가 손으로 띄운 etude-linux 컨테이너 하나가 55GB 로 불어 k3d 가 DiskPressure 로 멈췄다 (2026-11-25).
#
# 대상: etude 샌드박스 이미지(etude-linux, etude-linux-db, etude-k8s, etude-linux-systemd, etude-ssh, etude-linux-net, etude-linux-kafka, etude-linux-ai, etude-linux-comm, etude-linux-nosql, etude-linux-rabbitmq)로 만든 컨테이너 중
#   - 멈춘 것 전부
#   - 실행 중이지만 1시간 넘게 돈 것 (verify·손 시험은 몇 분 안에 끝난다)
# 제외: 백엔드가 만든 학습자 세션(label etude=sandbox). 그 밖의 컨테이너(etude-db, k3d, 개인 프로젝트)는 건드리지 않는다.
#
# 사용: scripts/clean-test-containers.sh          # 지울 목록만 보여 준다
#       scripts/clean-test-containers.sh --apply  # 실제로 지운다 (익명 볼륨 포함)
set -euo pipefail
export DOCKER_HOST="${DOCKER_HOST:-unix://$HOME/.colima/default/docker.sock}"

IMAGES="etude-linux etude-linux-db etude-k8s etude-linux-systemd etude-ssh etude-linux-net etude-linux-kafka etude-linux-ai etude-linux-comm etude-linux-nosql etude-linux-rabbitmq"
apply=0; [ "${1:-}" = "--apply" ] && apply=1

targets=()
for img in $IMAGES; do
  docker image inspect "$img" >/dev/null 2>&1 || continue
  # 탭은 공백 IFS 라 빈 칸(라벨 없음)이 합쳐져 열이 밀린다. 공백이 아닌 구분자를 쓴다
  while IFS='|' read -r id name state label running size; do
    [ -n "$id" ] || continue
    [ "$label" = "sandbox" ] && continue
    if [ "$state" = "running" ]; then
      case "$running" in *hour*|*day*|*week*|*month*|*year*) ;; *) continue ;; esac
    fi
    printf '%s\t%s\t%s\t%s\t%s\n' "$name" "$img" "$state" "$running" "$size"
    targets+=("$id")
  done < <(docker ps -a --filter "ancestor=$img" --format '{{.ID}}|{{.Names}}|{{.State}}|{{.Label "etude"}}|{{.RunningFor}}|{{.Size}}')
done

if [ ${#targets[@]} -eq 0 ]; then
  echo "남은 테스트 컨테이너 없음"
  exit 0
fi

# 같은 컨테이너가 여러 이미지 필터에 걸릴 수 있어 중복을 없앤다
uniq_targets=$(printf '%s\n' "${targets[@]}" | sort -u)
echo "대상 $(echo "$uniq_targets" | wc -l | tr -d ' ')개"
if [ $apply -eq 1 ]; then
  for id in $uniq_targets; do docker rm -f -v "$id" >/dev/null && echo "지움 $id"; done
else
  echo "(지우려면 --apply)"
fi
