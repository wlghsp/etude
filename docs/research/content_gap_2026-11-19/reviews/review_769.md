# 점검 기록 — 세트 769 (리눅스: RPM 패키지 점검 상황집)

- 점검자: 독립 서브에이전트(Sonnet, 읽기 전용). 판정: CHANGES_REQUIRED(차단 3) → 반영. 작성은 서브에이전트(Sonnet). 18회차(리눅스 운영 보강, RPM 계열 패키지 관리가 거의 없던 빈틈). 단원 58 짝 실습, linux-systemd(Rocky 9) 샌드박스.
- 근거: 24·382·538 과 대조. rpm -Va 결과에서 설정 아닌 변경 가리기, 승인된 변경을 남긴 채 권한·소유자 되돌리기, 패키지 소속 없는 실행 파일, changelog 로 백포트된 CVE 가리기, .rpmnew 합치기, 서명 검사 없이 켜진 저장소, 손수정한 유닛 파일을 drop-in 으로 옮기기가 새롭다. 저장소 접속이 없어 로컬 rpm 데이터베이스와 파일만 쓴다.
- 차단: 순서 문제 힌트가 순서를 나열함, 7번 체크가 스스로 daemon-reload 해서 학습자의 reload 가 채점되지 않음, 6번 "설정 파일은 고치지 않는다"가 채점되지 않음.
- 권고: nodocs 이미지라 rpm --setperms 가 오류를 많이 내는 점 안내, 7번 제목이 해법을 말함, 6번 해설의 기본값 표현, 5번 설명의 서비스 문장, legacy_mode 주석 처리 허용 여부.
- 사실 확인(Rocky 9.8, rpm 4.16.1.3, systemd 252 실측): rpm -Va 열 형식, setperms 뒤 setugids 는 setuid 를 지우고 반대 순서는 복구, reload 없이 만든 drop-in 은 NeedDaemonReload=yes, changelog 에 없는 CVE 4건, systemctl edit --stdin 은 252 에 없음.

## 반영 결과

- 순서 문제 힌트를 방향만 주게 바꿨다.
- 7번 체크에서 daemon-reload 를 빼고 NeedDaemonReload=no 와 적용된 TimeoutStopUSec 을 본다. reload 를 빼먹은 답은 실패한다(실측).
- 6번: setup 이 .repo 파일 md5 를 기록하고, 고치지 않았는지 보는 체크를 더했다. 목록을 쓴 뒤 gpgcheck 를 고치는 우회는 실패한다(실측).
- 권고: 2번 힌트에 nodocs 오류는 정상이며 rpm -V 로 확인하라고 안내, 7번 제목을 증상으로 바꿈, 6번 해설을 "이 이미지의 [main] 값"으로 고침, 5번 설명 정리, legacy_mode 는 지우거나 주석 처리 모두 인정하고 해설에 적음.
- 검증: verify 3회 연속 통과 7·실패 0, check_check_labels 0건.
