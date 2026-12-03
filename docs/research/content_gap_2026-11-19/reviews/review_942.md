# 점검 기록 — 세트 942 (k8s 단원 64 쉬운 실습: cp·wait·replace --force)

- 배경: 후보 `docs/research/k8s_books_2026-12-03.md` 3번. 퀴즈 211·310(kubectl 도구 모음) 뒤에 쉬운 실습이 없던 자리. 배치 `2026-12-03_zzzzzzzzzzzzzzzzz_gap_reorder_k8s_books_2.sql`(310 뒤).
- 점검자: 독립 서브에이전트(Sonnet, 읽기 전용). 판정 CHANGES_REQUIRED(차단 1).
- 차단: 1번 풀이 주석이 tar 안내 조건을 거꾸로 씀("/ 가 빠지면" → 실제로는 / 로 시작할 때).
- 참고: setup 의 heredoc·YAML 인용, Job 완료 뒤에만 얻는 결과, UID 비교 모두 의도대로. 1번은 `kubectl exec ... cat` 으로도 통과(결과 기반이라 받아들임). 3번 풀이는 apply 거부를 먼저 보여 주느라 4줄.

## 반영 결과

- 주석을 "Pod 쪽 경로가 / 로 시작하면" 으로 고치고 생성물을 다시 만들었다. 사실 정정 한 줄이라 재검토는 생략.
- 구현자 자체 수정: verify 가 풀이를 그대로 실행하므로 거부되는 `kubectl apply` 줄에 `|| true` 를 붙였다.
- `검증됨`(맥 스튜디오 k3d v1.35.5+k3s1, 2026-12-03): verify:quests 3회 연속 통과. 943·944 는 운영과 같은 쿼터·LimitRange 네임스페이스에서 정리 없이 이어 풀어도 성공(최대 pods 6/12, limits.cpu 750m/4).
