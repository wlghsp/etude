# 점검 기록 — 세트 703 (k8s: 롤아웃·Pod 스펙·Kustomize 응용 5)

- 점검자: 독립 서브에이전트(Sonnet, 읽기 전용). 1차 CHANGES_REQUIRED (차단 3, 권고 6) → 재점검 CHANGES_REQUIRED (차단 1) → 반영(재점검 상한). 작성·반영은 서브에이전트(Sonnet). 실습 부족 점검(2026-11-24) 7회차.
- 근거: 단원 63(16세트 중 실습 5) 짝 실습. 26·163·217·230·236·311·345·482·494·647·667·672·682·702 와 대조. 떠 있는 Deployment 에 kustomize labels, overlay 에서 빼기, 폴더 밖 파일 제한, $(VAR) 순서, required 어피니티 풀기, undo 가 ConfigMap 은 되돌리지 않음, 라벨로 여러 종류 재시작, PVC 보존 정책이 새롭다.
- 확인: 학습자 이미지의 busybox diff 로 kubectl diff -k 가 정상 동작(0/1/2), $(VAR) 는 앞에 정의된 변수와 envFrom 만 풀린다(k3s v1.35).

## 반영 결과

- 703:6·703:8(차단): podManagementPolicy Parallel 에서는 undo 만으로 멈춘 Pod 가 바로 교체돼 "직접 지워야 한다"는 전제가 틀렸고, 기본 정책에서는 682:3 과 같은 교훈이라 "되돌렸는데 설정(ConfigMap)은 그대로"로 교체. 퀴즈 8 도 같은 교훈이라 바꿨으나 재점검에서 163 의 "StatefulSet 을 지우면"(PVC 남음)과 겹쳐 persistentVolumeClaimRetentionPolicy(whenScaled/whenDeleted) 문제로 다시 교체(로컬 v1.35 에서 동작 확인).
- 703:7(차단): setup 직후 바로 재시작하면 첫 ReplicaSet 전이라 리비전이 1 로 남아 정답도 간헐적으로 실패해 setup 에서 rollout status 대기.
- 703:5(차단): setup 직후 PodScheduled 사유가 비어 있을 수 있어 setup 에서 사유가 생길 때까지 대기.
- 703:4 참조 체크를 변수별로, 설명을 "일부 풀리지 않은"으로. 703:1·7·10 힌트 정정·약화.
- 재검증: 실습 7/7 통과(무행동 실패).
