# 점검 기록 — 세트 989 (리눅스 단원 58 실습: systemd 타이머 운영)

- 배경: 책 보강 후보 8번(`docs/research/linux_net_books_2026-12-03.md`). 984 뒤. 배치 `2026-12-03_zzzzzzzzzzzzzzzzzzzzzzzzzzz_gap_reorder_linux_books_3.sql`.
- 기존과 나눈 것:
  - 382: 타이머 만들기. 989 는 평일 달력 표현식과 Persistent 를 다룬다.
  - 431: 타이머 키 퀴즈. 989 는 실패한 작업 읽기와 시작 못 한 타이머 고치기를 다룬다.
  - 547: systemd-run 으로 걸기. 989 는 걸어 둔 임시 예약을 찾아 취소한다.
- 점검자: 독립 서브에이전트(Sonnet, 읽기 전용). 1차 CHANGES_REQUIRED, 재검토 1회차 PASS.
- 1차 차단: linger 퀴즈 정답이 길이 기준(1.5배)을 넘었다(1.88배).
- 1차 권고:
  - 'Mon-Fri 2:30' 표기가 맞는지 불확실하다.
  - 3번 해설 "Unit= 줄을 지워도 된다" 가 모호하다.

## 반영 결과

- 정답을 'loginctl enable-linger 를 켠다' 로 줄였다.
- 3번 해설을 "타이머와 서비스 이름이 같으면 Unit= 줄이 필요 없다" 로 풀었다.
- 'Mon-Fri 2:30' 은 실측으로 확인해 유지했다. `systemd-analyze calendar` 가 `Mon..Fri *-*-* 02:30:00` 으로 정규화한다.
- `검증됨`(클라우드 컨테이너): 수정 전 verify:quests 3회, 수정 후 1회 모두 4/4. 클라우드에서는 로키 미러가 막혀 실제 이미지를 못 만들었다. 그래서 984 와 같이 기반 이미지 `rockylinux/rockylinux:9-ubi-init` 으로 검증했다.
