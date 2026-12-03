# 점검 기록 — 세트 946 (k8s 단원 62 실습: Service 뒤의 엔드포인트 읽기)

- 배경: 후보 `docs/research/k8s_books_2026-12-03.md` 10번(Networking and Kubernetes 4~5장 관점). 학습자는 노드 iptables 를 못 보므로 kube-proxy 의 입력인 EndpointSlice 를 읽는 실습으로 만들었다. 배치 `2026-12-03_zzzzzzzzzzzzzzzzzzz_gap_reorder_k8s_books_4.sql`(303 뒤, 653 앞).
- 점검자: Codex(맥 스튜디오, `scripts/review/codex-review.sh --effort medium`, 기준 f26275b). 1차 판정 CHANGES_REQUIRED(차단 3, 권고 0).
- 1차 검증: 맥 k3d verify:quests 3회 3/3 통과, 3번 라벨 방법 2회 통과 (`검증됨`).

## 1차 차단 (요지)

1. 1번 채점이 포트 불일치를 확인하지 않아, 포트를 고친 뒤 `port` 라고 적어도 통과한다.
2. 3번은 요청 20회 표본으로만 판단해 무행동이 약 0.03% 확률로 통과한다. EndpointSlice 에서 대상 UID 의 ready 를 보고, deletionTimestamp 도 확인하라.
3. 2·3번 네트워크 체크가 최악의 경우 15초 제한을 넘는다.

## 반영 결과

1. 채점이 Service targetPort 를 Deployment containerPort 와 비교하고, 장애가 없는 Service 는 오답으로 처리한다.
2. 3번은 원래 UID 의 엔드포인트가 ready=true 로 남아 있으면 실패(라벨 방법은 목록에서 빠져 통과). Pod 는 UID 같고 deletionTimestamp 가 없어야 한다. 요청 확인은 6회.
3. 2번은 exec 한 번으로 셋을 부르고 전체 9초 안에서만 재시도, 3번 요청은 6회 × 1초 제한.
