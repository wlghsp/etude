# 점검 기록 — 세트 984 (리눅스 단원 58 실습: systemd 소켓 활성화)

- 배경: 책 보강 후보 3번 뒷부분(`docs/research/linux_net_books_2026-12-03.md`). 547 뒤. 배치 `2026-12-03_zzzzzzzzzzzzzzzzzzzzzz_gap_reorder_linux_books_1.sql`.
- 점검자: 독립 서브에이전트(Sonnet, 읽기 전용). 판정 PASS(차단 0, 권고 4).
- 권고: 3번에서 서비스를 멈추지 않아도 통과(옛 프로세스가 응답), 2번이 Accept=yes 를 확인하지 않음, 2·4번 힌트가 단계를 그대로 알려 줌, 빈칸 오답이 비현실적이고 힌트로 소거됨. 참고: 1번 해설의 ACTIVATES 표기.

## 반영 결과

- 3번: setup 이 서비스의 InvocationID 를 `/var/lib/etude/clock.inv` 에 적고, 채점이 연결 뒤 다른 InvocationID(새로 뜬 서비스)인지 본다.
- 2번: `systemctl show -p Accept` 가 yes 인지 보는 조건을 더했다.
- 2·4번 힌트를 방향만 남기고, 빈칸 오답을 `fork`·`multi` 로, 힌트를 no 의 뜻을 말하지 않게 바꿨다. 1번 해설은 "- 로 보이고" 로 고쳤다.
- `검증됨`(클라우드 컨테이너): 반영 전 3회·반영 후 3회 verify:quests 모두 5/5. 단, 클라우드에서 Rocky 저장소가 막혀 실제 `etude-linux-systemd` 이미지를 못 만들어, 기반 이미지 `rockylinux/rockylinux:9-ubi-init`(실제 이미지는 여기에 logrotate·rsyslog 만 더함)으로 검증했다.
