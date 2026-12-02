-- 세트 109 #11 힌트: 백틱 하나짜리 코드 안에 백틱(`이름`)을 넣어 코드 모양이 깨졌다 (짝 없는 `` 가 글자로 남음).
-- 안에 백틱이 든 코드는 더 긴 백틱(``)으로 감싼다. 여러 번 실행해도 안전하다: REPLACE 는 옛 문장이 있을 때만 바꾼다.
UPDATE quest SET hint = REPLACE(hint, '테이블마다 `-- Table structure for table `이름`` 주석이', '테이블마다 `` -- Table structure for table `이름` `` 주석이') WHERE quest_set_id = 109 AND order_index = 11 AND INSTR(hint, '테이블마다 `-- Table structure for table `이름`` 주석이') > 0;
