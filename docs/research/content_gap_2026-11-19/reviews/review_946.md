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

## 재검토 1회째 (Codex, 2406564)

- 맥 k3d verify:quests 3회 3/3 통과, 3번 라벨 방법 통과, 1번 "고친 뒤 원래 원인 적기" 풀이는 의도대로 실패 (`검증됨`). 지난 차단 1~3 은 다시 지적되지 않음.
- 판정 CHANGES_REQUIRED. 새 차단 2: (1) 3번에서 대상 말고 다른 Pod 하나까지 빼도 통과 (2) 1번에서 컨테이너에 `/tmp/healthy` 를 만들어 준비 검사를 통과시킨 뒤 원인을 적어도 통과. 권고 1: EndpointSlice 조회 실패를 채점 실패로.

### 반영 결과

1. setup 이 대상 외 Pod 두 개의 UID 를 적어 두고, 채점은 둘 다 ready=true 엔드포인트로 남았는지 확인한다(라벨 방법으로 새 복제본이 더해지는 것은 허용).
2. 원인이 readiness 인 Service 는 엔드포인트가 있고 모두 ready=false 여야 정답으로 본다.
3. EndpointSlice 조회가 실패하면 채점 실패.

## 재검토 2회째 (Codex, d7fa1cf, 상한)

- 맥 k3d verify:quests 3회 3/3 통과. 추가 확인 4개 모두 의도대로(라벨 방법 통과, 다른 Pod 까지 빼기·`/tmp/healthy` 만들기·고친 뒤 적기는 실패) (`검증됨`). 1회째 지적은 다시 나오지 않음.
- 판정 CHANGES_REQUIRED. 새 차단 1: 1번에서 셀렉터가 원인인 Service 를 지운 뒤 원래 원인을 적으면 통과(조회 실패를 selector 로 판정). 권고 1: setup 이 초기화 실패를 드러내지 않음.
- 상한에 닿아 자동 재검토는 멈췄다.

### 반영 결과

- 차단: 1번 채점이 Service·Deployment 조회에 실패하면 실패로 처리한다(작은 수정).
- 권고: 받아들이지 않음. 맥 검증에서 초기화 실패가 없었고, 실패하면 정답 예시도 통과하지 못해 학습자가 다시 시작하면 된다.
- 마지막 수정(2ede549) 검증: 맥 k3d verify:quests 3회 3/3 통과, Service 를 지운 뒤 원인 적기는 실패 (`검증됨`). Codex 재검토는 상한이라 돌리지 않았다.
