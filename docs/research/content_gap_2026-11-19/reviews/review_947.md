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
