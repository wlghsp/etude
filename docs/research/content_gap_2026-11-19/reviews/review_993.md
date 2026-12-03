# 점검 기록 — 세트 993 (리눅스 단원 59 실습: 부팅 깊게)

- 배경: 책 보강 후보 12번(`docs/research/linux_net_books_2026-12-03.md`). 541 뒤. 배치 `2026-12-03_zzzzzzzzzzzzzzzzzzzzzzzzzzzzzzz_gap_reorder_linux_books_5.sql`.
- 형식: 부트로더가 없어 /proc/cmdline·blkid·fstab·lsinitrd 표본을 무작위로 만들어 읽고 고친다. GRUB·initramfs·비밀번호 복구는 퀴즈로 다룬다.
- 점검자: 독립 서브에이전트(Sonnet, 읽기 전용). 1차 CHANGES_REQUIRED, 재검토 1회차 PASS.
- 1차 차단: GRUB 문항이 RHEL 9 의 BLS 항목을 고려하지 않았다. mkconfig 만으로는 기존 항목 옵션이 안 바뀔 수 있다.
- 1차 권고:
  - nofail 이 536·447 과 겹친다.
  - noauto 로도 "멈추지 않게" 를 만족할 수 있다.
- 첫 초안의 자체 버그: 3번에서 필요 없는 virtio_blk 가 빠지면 정답이 비었다. 빠지는 모듈을 raid1·nvme·xfs 중 하나로 바꿨다.

## 반영 결과

- GRUB 문항: "RHEL 9 의 모든 설치 커널 항목에 옵션 더하기" 로 바꾸고 정답을 grubby --update-kernel=ALL 로 했다. 해설에 BLS 와 확인 방법을 적었다.
- 2번:
  - 머리 주석에 536·447 과의 차이를 적었다(blkid 와 대조해 직접 찾아 그 줄만 고친다).
  - 문제에 "다시 붙이면 자동 마운트" 를 넣었다. 채점도 noauto 가 없어야 통과한다.
- 1번 루트 후보에서 vfat 를 뺐다. 3번 문구를 다듬었다.
- `검증됨`(클라우드 컨테이너): verify:quests 수정 전 3회, 수정 후 3회 모두 3/3.
