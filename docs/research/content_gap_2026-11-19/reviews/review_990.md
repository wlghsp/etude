# 점검 기록 — 세트 990 (리눅스 단원 59 실습: 장치 파일과 sysfs)

- 배경: 책 보강 후보 9번(`docs/research/linux_net_books_2026-12-03.md`). 761 뒤, 심화 817 앞. 배치 `2026-12-03_zzzzzzzzzzzzzzzzzzzzzzzzzzzz_gap_reorder_linux_books_4.sql`.
- 기존과 나눈 것:
  - 796: 장치 파일 만들기. 990 은 장치 번호로 같은 장치를 알아본다.
  - 587: /sys 의 MTU 하나 읽기. 990 은 /sys 만으로 보고 스크립트를 쓴다.
  - 새로 다룬 것: /dev/full 로 쓰기 실패를 시험하고, udev 규칙 표본을 읽는다(컨테이너에 udev 가 없다).
- 점검자: 독립 서브에이전트(Sonnet, 읽기 전용). 판정 PASS(차단 0, 권고 1).
- 권고: 빈칸 오답 `link_mode`·`flags` 는 실제 sysfs 파일이다. flags 에 UP 비트도 있어 오답으로 보기 어렵다.
- 점검자 확인(udev): 4번 정답 backup_part2·usb_vendor 가 ATTRS 의 부모 탐색, ENV{DEVTYPE}, %n 동작과 맞다.

## 반영 결과

- 빈칸 오답을 없는 이름(`linkstate`·`link_status`·`ifstate`)으로 바꿨다. 해설에 그 사실과 carrier·flags 설명을 남겼다.
- 퀴즈 2 정답을 줄였다(1.48배 → 약 1.0배).
- `검증됨`(클라우드 컨테이너): verify:quests 수정 전 4회, 수정 후 1회 모두 4/4.
