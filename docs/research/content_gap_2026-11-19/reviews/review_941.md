# 점검 기록 — 세트 941 (k8s 단원 63 쉬운 실습: 조회·권한)

- 배경: 후보 `docs/research/k8s_books_2026-12-03.md` 2번. 퀴즈 205·308(네임스페이스·조회·권한 기본) 뒤에 쉬운 실습이 없던 자리. 학습 계정은 네임스페이스 edit 와 노드·네임스페이스 읽기뿐이라 네임스페이스 만들기·`-A` 는 과제로 넣지 않았다. 배치 `2026-12-03_zzzzzzzzzzzzzzzzz_gap_reorder_k8s_books_2.sql`.
- 점검자: 독립 서브에이전트(Sonnet, 읽기 전용). 1회차 CHANGES_REQUIRED(차단 1), 재검토 1회차 PASS.
- 차단: 2번 setup 의 Deployment 이름에 난수 명령 치환이 metadata·selector·라벨 세 곳에 따로 들어가 값이 달라지고, selector 불일치로 Deployment 가 만들어지지 않아 정답도 실패.
- 참고: 1번 기대값 yes/no/yes 는 permission-probes 와 맞고 채점이 실제 can-i 로 다시 계산함. 1번 추측 1/8 은 받아들임.

## 반영 결과

- 이름을 셸 변수(a1·a2·a3)로 한 번씩 뽑아 세 곳에 같은 값을 쓰게 했다. 접두사도 api·web·batch 로 나눴다.
- 생성기 점검이 "복제본 수가 0 이다" 를 정답을 드러내는 이름으로 잡아 "복제본 수를 바꿨다" 로 바꿨다.
- `검증됨`(맥 스튜디오 k3d v1.35.5+k3s1, 2026-12-03): verify:quests 3회 연속 통과. 943·944 는 운영과 같은 쿼터·LimitRange 네임스페이스에서 정리 없이 이어 풀어도 성공(최대 pods 6/12, limits.cpu 750m/4).
