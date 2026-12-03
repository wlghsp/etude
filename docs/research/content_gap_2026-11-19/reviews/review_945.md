# 점검 기록 — 세트 945 (k8s 단원 65 실습: 하나만 돌아야 하는 앱)

- 배경: 후보 `docs/research/k8s_books_2026-12-03.md` 7번(Kubernetes Patterns 의 싱글톤 관점). Lease·리더 선출은 기존 세트에 0건. 학습 계정의 edit 에 leases 권한이 있음을 맥 스튜디오 k3d(v1.35)에서 확인(만들기·읽기·patch·replace·지우기, 다른 네임스페이스는 거부). 배치 `2026-12-03_zzzzzzzzzzzzzzzzzz_gap_reorder_k8s_books_3.sql`(944 뒤).
- 점검자: 독립 서브에이전트(Sonnet, 읽기 전용). 판정 PASS(차단 0, 권고 1).
- 권고: 3번의 무작위 Pod 이름(4자리)이 겹치면 Pod 가 둘만 생겨 정답이 실패할 수 있음(약 0.005%).
- 참고: 3번은 `/tmp/.s945_leader` 를 읽어도 통과하지만 결과가 같아 받아들임. renewTime 검사 창 -60~300초.

## 반영 결과

- Pod 이름을 `sync-a-…`, `sync-b-…`, `sync-c-…` 로 나눠 겹치지 않게 했다.

## 검증

- 맥 스튜디오 k3d(v1.35)에서 `verify:quests --set 945` 3회 모두 3/3 통과 (`검증됨`).
- 학습자 이미지(BusyBox 1.36.1)에서 2번 setup 을 그대로 돌려 renewTime 이 정확히 600초 전으로 만들어지는 것을 확인 (`검증됨`).
