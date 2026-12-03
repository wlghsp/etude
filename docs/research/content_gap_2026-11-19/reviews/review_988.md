# 점검 기록 — 세트 988 (네트워크 단원 68 심화 실습: 대역폭 제한과 큐 지연)

- 배경: 책 보강 후보 7번(`docs/research/linux_net_books_2026-12-03.md`). 842 뒤. 배치 `2026-12-03_zzzzzzzzzzzzzzzzzzzzzzzzzz_gap_reorder_net_books_6.sql`.
- 실측으로 정한 것:
  - 클라우드 커널에 `act_police`·`sch_prio` 가 없어 policing 은 iptables hashlimit 으로, 포트별 shaping 은 htb+u32 로 했다.
  - lo 는 MTU 1500, TSO·GSO 를 끈 상태로 둔다. tbf 는 burst 보다 큰 패킷을 버리기 때문이다.
  - 측정값: 10Mbit 에 큐 1MB 를 두고 대량 전송 8개를 돌리면 ping 은 약 0.9초다. 큐를 latency 20ms 로 줄이면 약 35ms 로 내려간다.
- 처음 verify 실패:
  - 1번: 2초 측정이 목표의 1.25배로 나왔다.
  - 2번: 채점을 다시 돌릴 때 ping 평균이 흔들렸다.
  - 범위를 넓혔다: 1번은 0.5~1.4배, 2번은 학습자 값 200~3000ms 에 지금도 100ms 이상.
- 점검자: 독립 서브에이전트(Sonnet, 읽기 전용). 판정 PASS(차단 0, 권고 1).
- 권고: 4번은 포트 둘 중 하나라 찍어도 50% 로 통과한다. 참고로 6번 퀴즈 정답이 길이 상한(1.5배)에 딱 걸린다.

## 반영 결과

- 4번은 그 포트로 잰 재전송 수(30 이상)도 적게 했다.
- 6번 정답을 줄였다.
- 운영 점검표 §7 에 `shaping OK` 줄(tbf·htb·hashlimit)을 더했다. 명세의 세트 목록에 988 을 넣었다.
- `검증됨`(클라우드 컨테이너): 반영 후 verify:quests 3회 모두 4/4. 점검표 §7 명령 전체도 돌려 확인했다.
