# 점검 기록 — 세트 729 (리눅스: 권한·커널 진단 실습 3)

- 점검자: 독립 서브에이전트(Sonnet, 읽기 전용). 판정: 1차 CHANGES_REQUIRED(차단 2, 권고 6) → 재점검 PASS. 작성은 서브에이전트(Sonnet). 실습 부족 점검(2026-11-24) 11회차.
- 근거: 단원 59 짝 실습. 21·65·77·173·272·428·432·517·543·550·652·681·711·725·728 과 대조. sticky 폴더의 protected_regular·protected_symlinks, strace 샘플 로그에서 막힌 파일 고르기, sysctl 오타 키, bind mount 된 /etc/hosts 와 sed -i busy, 돌고 있는 프로세스의 umask(/proc/PID/status), memory.events 의 oom_kill 과 사용률, tainted 비트가 새롭다.
- 1차 차단: 729:6(cpu.max·nr_throttled·memory.max 읽기)이 725:1·77 과 겹침, 729:1 체크가 상대 경로 링크를 거부.
- 1차 권고: 729:5 설정 파일만 보고 풀림, 729:6·8·9 힌트, 729:4 hosts 를 비웠을 때 localhost 복구.
- 환경 확인: 운영 호스트(구현자가 ssh 로 읽기만 함)는 fs.protected_regular=2, protected_symlinks=1, protected_hardlinks=1, Docker 런타임 runc, cgroup v2 로 로컬과 같다. sed -i 는 bind mount 된 /etc/hosts 에서 "Device or resource busy" 로 실패한다.

## 반영 결과

- 729:6 은 memory.events 의 oom_kill 과 memory.current/memory.max 사용률(소수점 버림) 과제로 교체, 헤더 주석 수정. 729:1 은 readlink -f 로 비교.
- 729:5 는 기동 뒤 설정과 실제 umask 를 어긋나게 해 /proc 를 읽어야만 풀림. 729:8·9 힌트 낮춤, 729:4 setup 이 localhost 줄 복구.
- 재검증: 실습 7/7 통과 3회 연속(무행동 실패).
