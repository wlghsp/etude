# 점검 기록 — 세트 987 (네트워크 단원 43 심화 실습: 경로 MTU 블랙홀)

- 배경: 책 보강 후보 6번(`docs/research/linux_net_books_2026-12-03.md`). 844 뒤. 배치 `2026-12-03_zzzzzzzzzzzzzzzzzzzzzzzzz_gap_reorder_net_books_5.sql`.
- 재현 방법(실측): lo 에 /32 주소를 붙이고 INPUT 에 `-m length` 로 큰 패킷을 ICMP 없이 버린다. lo 의 TSO·GSO 를 꺼야 INPUT 이 실제 세그먼트 크기를 본다. 켜 두면 64KB 덩어리로 보여 route mtu·advmss·TCPMSS·lo mtu 어느 것으로 고쳐도 멈춘다. OUTPUT 에 두어도 같은 이유로 안 된다.
- 새 커널 모듈 xt_length: 운영 점검표 §7 에 `length OK` 확인 줄을 더했고, 명세의 세트 목록에도 넣었다.
- 점검자: 독립 서브에이전트(Sonnet, 읽기 전용). 판정 PASS(차단 0, 권고 1).
- 권고: INPUT 앞에 ACCEPT 규칙을 끼워 넣으면 length 규칙이 남아 있어도 3번을 통과할 수 있다.

## 반영 결과

- 채점에서 INPUT 이 정책 줄(ACCEPT)과 그 규칙 하나뿐인지 본다. 읽기 쉽게 규칙 읽기를 `{ }` 로 묶었다.
- 받아들인 것: root 인 학습자가 `iptables -S` 로 "중간 경로" 규칙을 읽을 수 있다(982 와 같음). webd 는 한 번에 한 요청만 받는다(순차 요청에서는 문제없음).
- `검증됨`(클라우드 컨테이너): 반영 후 verify:quests 3회 모두 3/3. 완료 조건 이름 점검에서 987 지적 없음.
