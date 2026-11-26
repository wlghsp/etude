# 점검 기록 — 세트 758 (데이터베이스: 트랜잭션·동시성 실습 3)

- 점검자: 독립 서브에이전트(Sonnet, 읽기 전용). 판정: CHANGES_REQUIRED(차단 4) → 중복 과제 삭제와 반영. 작성은 서브에이전트(Sonnet). 실습 부족 점검(2026-11-24) 16회차.
- 근거: 단원 73 짝 실습. 367·371·415·502·503·557·558·561·637·638·717·732 와 대조. SHOW ENGINE INNODB STATUS 의 마지막 데드락 기록 읽기(분야 첫 등장), 인덱스 없는 UPDATE 가 훑은 행을 모두 잠그는 문제, INSERT…SELECT 가 원본 행에 거는 락, 동시 발급에서 겹치는 MAX+1 채번이 새롭다.
- 차단: 758:5 lock wait timeout 은 502:6·558:2~4 와 같은 실습, 758:7 락 순서는 502:9·10·638:5·10 과 같은 상황·해법, 758:2 리포트를 한 트랜잭션으로 묶기는 557:3·5 와 같은 도구·상황, 758:8 정답 보기가 가장 길고 해설에 이미지에서 확인했다는 사실과 다른 문장.
- 권고: 758:6 한 문장 MAX+1 이 운으로 33~40% 통과(비결정적)하고 학습자 스크립트가 멈추면 최악 24초, SLEEP 유지 검사가 주석·echo 로 통과, 힌트가 해법을 말함, 빈칸(WITH CONSISTENT SNAPSHOT)이 앞에서 가르치지 않은 지식.
- 채점 안전성: 학습자 스크립트는 nobody(DML·LOCK TABLES, MAX_STATEMENT_TIME 10)로 timeout 아래에서 실행, root 는 채점 SQL 만, 모든 경로에서 세션 KILL 과 데이터 초기화, utf8mb4.
- 사실 확인(MariaDB 10.6): UPDATE NOWAIT 는 문법 오류, SELECT FOR UPDATE NOWAIT/WAIT 동작, tx_isolation, innodb_deadlock_detect 기본 ON, 샌드박스 mariadbd 는 --skip-log-error.

## 반영 결과

- 758:2·5·7 을 삭제해 터미널 4개(데드락 기록 읽기, 인덱스 없는 락, INSERT…SELECT 복사 락, 청구서 번호)로 줄임.
- 채번 채점에 LOCK TABLES 로 출발선을 맞추는 게이트를 두어 한 문장 MAX+1 은 실패, 안전한 변형(AUTO_INCREMENT·카운터 표·SEQUENCE·FOR UPDATE)은 통과. 병렬 단계가 실패하면 마지막 발급을 건너뛰어 최악 약 10초.
- SLEEP 유지 검사를 실행 시간 측정으로 교체, 힌트에서 해법 제거, 객관식 길이 조정(56 대 57·51·59)과 해설 정정, 빈칸을 시퀀스 NEXTVAL 로 교체.
- 재점검은 생략하고 구현자가 재검증: 실습 4/4 통과 3회 연속(무행동 실패).
