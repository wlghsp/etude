독립 리뷰(Sonnet, 읽기 전용) 판정: CHANGES_REQUIRED

차단
1. 810:5 지연 측정 스크립트를 IO 스레드 상태만 보고 0 또는 8 을 찍게 써도 통과(채점 조건이 늘 같음).
2. 810:5 체크 1 이 IO 스레드를 다시 켠 직후 읽어 재채점 때 간헐 실패, 채점기가 학습자 상태를 먼저 고침.
3. 810:3 errant 판정이 binlog 파일만 확인해 sql_log_bin=0 + RESET MASTER, FLUSH·PURGE 로 우회 통과.
4. 810:6 힌트가 전환 순서 전체를 알려 줌.
5. 810:4 체크 이름이 함정을 미리 보여 줌.

권고: 채점 시간(wait_sync 반복), 810:5 시간 여유, 810:6 RESET SLAVE(ALL 없음) 거부, 810:4 skip-read-only 우회, 810:8 힌트와 slave_exec_mode 소개, 810:9 힌트의 순서 요약.

참고: 사실 확인(super_read_only 없음, root 의 read_only 우회, gtid 변수 값, slave_exec_mode 유효값) 모두 맞음, 정답 반복 통과, 무행동 실패.

## 반영 결과
- 차단1: IO 정지 시간을 채점마다 무작위(4~8초)로, 기대값을 정지 시간 기준으로, SQL 스레드만 멈추는 체크 추가(상수 출력은 이 체크에서 항상 실패).
- 차단2: 체크 1 에서 START 를 빼고 두 스레드가 Yes 가 아니면 실패, 다른 체크는 복구 후 MASTER_GTID_WAIT 로 따라잡은 뒤 끝냄.
- 차단3: replica 의 @@gtid_binlog_state 에 서버 2 항목이 있는지로 판정, 원본 @@gtid_binlog_pos 가 setup 값보다 전진했는지 확인(두 우회 모두 전체 실패).
- 차단4·5: 힌트를 방향만 남기고 줄임, 체크 이름 중립화.
- 권고: 스레드가 멈춰 있으면 대기를 바로 끝냄, Slave 스레드가 모두 꺼져 있으면 통과로 완화, skip-read-only 처리, slave_exec_mode 를 설명에서 먼저 소개, 810:9 힌트 수정.
- 남은 점: replica 에서만 sql_log_bin=0 으로 REVOKE 하는 경우와 probe 행 INSERT 후 DELETE 는 리뷰 판단대로 그대로 둠.
- 검증: 정답 10회 연속(재채점 2회씩) 통과, verify 3회 연속 통과 6, 실패 0.
