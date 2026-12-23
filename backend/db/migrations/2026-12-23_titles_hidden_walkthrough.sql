-- 번호가 겹치거나 화면 순서와 달라 앞 번호를 놓친 것처럼 보이던 세트 제목을 고친다(MongoDB 2 가 두 개, "실습 4" 뒤에 "실습 3" 등). 여러 번 실행해도 결과가 같다.
UPDATE quest_set SET title = '로그 기반 CDC 손연습: 커넥터가 읽을 수 있는 binlog, 커넥터 계정 권한, binlog 를 변경 이벤트로, 저장된 위치부터 이어 읽기' WHERE id = 1123;
UPDATE quest_set SET title = '로그 기반 CDC 손연습 2: ROW 로 바꿨는데 빠지는 변경, 행을 지운 원래 SQL, 롤백해도 남는 MyISAM 변경, 이벤트 없는 TRUNCATE, 소비자 오프셋에 맞춘 binlog 정리' WHERE id = 1504;
UPDATE quest_set SET title = '트랜잭셔널 아웃박스 손연습: 한 트랜잭션에 쓰기, 릴레이, 다시 보내도 중복 없게, 정리, 키로 파티션, 릴레이 지연' WHERE id = 1110;
UPDATE quest_set SET title = '아웃박스 운영 손연습: 취소된 주문의 유령 이벤트, 늦게 커밋된 행을 건너뛰는 릴레이, 릴레이 두 대의 중복, 뒤를 막는 실패 행과 백오프, 소비자 쪽 멱등 키, 파티션으로 정리' WHERE id = 1483;
UPDATE quest_set SET title = 'CDC·아웃박스 장애 손연습: MINIMAL 이미지의 빠진 이전 값, 커넥터를 막은 큰 트랜잭션, 중간에 바뀐 스키마, GTID 오프셋, 릴레이 인덱스와 순서' WHERE id = 1464;
UPDATE quest_set SET title = '소트·페이징 실습 5: 번호를 다 매기는 페이지, 무시된 DESC 인덱스, 식으로 정렬, NULL 을 뒤로' WHERE id = 1644;
UPDATE quest_set SET title = 'MongoDB 문서 1: 문서 모델링, 조회·수정 연산자, 배열 조건, 참조를 포함으로' WHERE id = 1691;
UPDATE quest_set SET title = 'MongoDB 문서 2: upsert 카운터, 배열 안 일부만 고치기, 중복 섞인 일괄 넣기, 작업 원자적으로 가져가기' WHERE id = 1701;
UPDATE quest_set SET title = 'MongoDB 인덱스 1: explain 읽기, 복합 인덱스 순서(ESR), 커버드 쿼리, 부분 고유 인덱스' WHERE id = 1692;
UPDATE quest_set SET title = 'MongoDB 집계 1: 집계 파이프라인, 배열 펼치기, 컬렉션 잇기, 한국 날짜로 묶기' WHERE id = 1693;
UPDATE quest_set SET title = 'MongoDB 복제셋 1: 복제셋, 장애 조치, priority 0 노드, 쓰기 보장(writeConcern)' WHERE id = 1694;
