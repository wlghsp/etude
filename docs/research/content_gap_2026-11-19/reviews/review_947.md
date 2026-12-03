# 점검 기록 — 세트 947 (k8s 단원 9 실습: 무엇을 지켜볼까)

- 배경: 후보 `docs/research/k8s_books_2026-12-03.md` 11번(Kubernetes Best Practices 3장의 RED·USE·오브젝트 상태 지표 관점). cgroup 스로틀링·메모리 한도(USE)는 725·806·729 에 있어 뺐다. 배치 `2026-12-03_zzzzzzzzzzzzzzzzzzzz_gap_reorder_k8s_books_5.sql`(763 뒤).
- 환경 확인(맥 k3d, `검증됨`): metrics-server 있음. 학습 계정으로 `auth can-i get pods.metrics.k8s.io` yes, `get --raw` 로 PodMetrics 읽힘. 응답은 공백 없는 한 줄 JSON, 메모리는 `…Ki`.
- 1차 검증: 맥 k3d verify:quests 3회 3/3 통과 (`검증됨`).
- 점검자: Codex(맥 스튜디오, medium, 기준 2ede549). 1차 판정 CHANGES_REQUIRED(차단 3, 권고 1).

## 1차 지적 (요지)

1. 2번은 API 를 부르지 않고 꾸민 파일도 통과한다.
2. 3번 힌트가 READY 열을 가용 수로 잘못 설명한다(READY 는 준비된 수, 가용은 AVAILABLE).
3. 1번 채점이 로그 조회 실패를 `0 0 0` 으로 받아들인다.
- 권고: 2번 setup 이 지표를 끝내 못 받아도 성공으로 끝난다.

## 반영 결과

1. 2번 채점이 `"kind":"PodMetrics"`, 학습 네임스페이스, Pod `meter`, 컨테이너 `main`, timestamp 를 확인하고, 적은 메모리 값이 지금 값의 절반~두 배 안에 있어야 통과한다.
2. 힌트를 READY(준비된/원하는)와 AVAILABLE 로 나눠 고쳤다.
3. 로그 조회가 실패하거나 비면 채점 실패.
4. 권고 반영: setup 은 지표를 90초 안에 못 받으면 안내를 내고 실패한다. 조회마다 `--request-timeout=5s`.

## 재검토 1회째 (Codex, 56a9de7)

- 맥 k3d verify:quests 3회 3/3 통과, 꾸민 JSON(`99999Ki`) 풀이는 실패 (`검증됨`).
- 판정 CHANGES_REQUIRED. 차단 2: (1) 키 문자열만 맞춘 깨진 JSON 이나 main 밖의 메모리 값도 통과 (2) 지표를 못 받으면 setup 이 최대 약 240초 걸리고, 실제 터미널(`terminal.ts` runSetupCmd)은 setup 실패를 보여 주지 않는다. 권고 2: 1번 숫자 형식 검사, 2번 힌트에 완성된 명령.

### 반영 결과

1. 2번 채점이 한 줄 JSON, `{"kind":"PodMetrics",` 시작, `"metadata":{"name":"meter","namespace":"<학습 ns>"`, timestamp, 끝의 `"containers":[{"name":"main","usage":{"cpu":…,"memory":"…Ki"}}]}` 모양을 확인하고, 메모리는 그 자리에서만 꺼낸다(학습 이미지에 jq 가 없어 grep 으로 모양을 본다).
2. setup 대기를 전체 45초 기한으로 줄이고 실패로 끝내지 않는다. 지표가 아직 없으면 학습자가 직접 부를 때 NotFound 를 보게 되고, 본문이 30초쯤 뒤 다시 부르라고 안내한다. setup 실패를 화면에 보여 주는 것은 플랫폼(`terminal.ts`) 변경이라 이 세트 범위 밖으로 남긴다.
3. 권고: 1번은 숫자 셋이 모두 음이 아닌 정수인지 확인한다. 2번 힌트는 완성된 명령 대신 API 경로의 짜임을 안내한다.

## 재검토 2회째 (Codex, ae378dd, 상한)

- 맥 k3d verify:quests 3회 3/3 통과. 실제 응답이 `{"kind":"PodMetrics",` 로 시작하고 `"metadata":{"name":…,"namespace":…` 순서이며 containers 가 마지막 키인 한 줄 JSON 임을 확인. 키만 맞춘 깨진 JSON 풀이는 실패 (`검증됨`).
- 판정 CHANGES_REQUIRED. 차단 1: 정해진 조각을 모두 갖췄지만 중간 문법이 깨진 JSON 은 통과할 수 있다(JSON 파서로 검증하라). 권고 1: 45초 기한을 마지막 요청·sleep 에도 적용.

### 반영 결과

- 차단: 받아들이지 않고 남긴다. 학습 이미지(busybox)에 jq·python 같은 JSON 파서가 없고, 그런 파일을 만들려면 진짜 응답 모양을 거의 그대로 흉내 내야 해 API 를 부르는 것보다 어렵다. 위협 모델(학습자 자기 점수)에서 영향이 작다.
- 권고: 남은 시간이 6초(요청 3초 + sleep 3초) 이상일 때만 다시 시도해 전체 45초 안에 끝나게 했다.
- 마지막 수정(798870c) 검증: 맥 k3d verify:quests 3회 3/3 통과 (`검증됨`). 맥 k3d metrics-server 는 v0.8.1, `--metric-resolution=15s`. 운영 값은 미확인(k3s 기본이면 같을 것으로 추정).
