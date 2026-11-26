# 점검 기록 — 세트 784 (데이터베이스: 트랜잭션·동시성 실습 4)

- 점검자: 독립 서브에이전트(Sonnet, 읽기 전용). 판정: CHANGES_REQUIRED(차단 2) → 반영. 작성은 서브에이전트(Sonnet). 19회차(DB 운영 보강). 단원 73 짝 실습.
- 근거: 502·503·558·637·638·758·768 과 대조. 데드락 기록 읽기·인덱스 없는 락·막는 세션 하나 끊기는 기존에 있어 빼고, "없으면 넣기"의 gap·insert intention 데드락, 외래 키 S 락 승격 데드락, 대기 사슬의 뿌리만 끊기(가장 오래된 읽기·가장 많이 쥔 배치·sys 뷰 KILL 대상은 미끼), 1205 뒤 COMMIT 으로 반만 남은 이체와 innodb_rollback_on_timeout, root 에는 적용되지 않는 init_connect 의 autocommit=0, READ COMMITTED 와 binlog_format=STATEMENT 의 1665 를 다룬다.
- 차단: 5번 체크가 --print-defaults 전체를 grep 해 덮어쓰기 파일(init_connect='')로 고친 정당한 풀이를 거절, 6번 체크 이름이 원인과 해법을 드러냄.
- 권고: 3번 진단 중 남긴 UPDATE 로 영구 실패, 9번 순서 문제 괄호가 단계를 서술하고 실습 3번과 겹침, 2번 foreign_key_checks=0 우회.
- 사실 확인(10.6.23 실측): FOR UPDATE NOWAIT 은 1205(MySQL 8 의 3572 아님), REPEATABLE READ 스냅샷은 첫 읽기 때, 1205 는 문장만·1213 은 트랜잭션 전체를 되돌림, 데드락 기록의 lock_mode 표기, 재시작 뒤 /etc/mysql 원상 복구 완전, 체크는 복구용 사본을 읽지 않음.

## 반영 결과

- 5번 체크가 init_connect 의 마지막 값만 보게 고쳐 덮어쓰기 파일 풀이가 통과한다(실측). 6번 체크 이름을 유지 조건 위주로 바꿨다.
- 3번 재고 확인을 id1<=9 AND id2<=8 로 완화하고 web·api 세션이 끝났는지 보는 조건은 유지했다.
- 9번 순서 문제의 단계 나열 괄호를 뺐다(인접 쌍 고정 유지).
- 2번에 앱 스크립트의 foreign_key_checks 사용과 전역 값 확인을 더해 외래 키 검사를 끄는 우회가 실패한다(실측).
- 검증: verify 3회 연속 통과 6·실패 0, check_check_labels 0건.
