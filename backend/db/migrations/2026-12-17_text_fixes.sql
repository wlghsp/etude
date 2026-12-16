-- 문구 바로잡기 (2026-12-16 작업, 12-17 날짜).
-- 1) 힌트에 줄바꿈 대신 글자 그대로의 \n 이 보이던 39곳: 실제 빈 줄로 바꾼다. REPLACE 라 두 번 적용해도 같다.
-- 2) 객관식 정답 의심·전제 누락 7문항 (보기 길이 균형 작업 중 발견).
UPDATE quest SET hint = REPLACE(hint, '\\n확인:', '

확인:') WHERE quest_set_id = 97 AND order_index = 8;
UPDATE quest SET hint = REPLACE(hint, '\\n확인:', '

확인:') WHERE quest_set_id = 97 AND order_index = 9;
UPDATE quest SET hint = REPLACE(hint, '\\n확인:', '

확인:') WHERE quest_set_id = 97 AND order_index = 11;
UPDATE quest SET hint = REPLACE(hint, '\\n확인:', '

확인:') WHERE quest_set_id = 97 AND order_index = 12;
UPDATE quest SET hint = REPLACE(hint, '\\n확인:', '

확인:') WHERE quest_set_id = 98 AND order_index = 8;
UPDATE quest SET hint = REPLACE(hint, '\\n확인:', '

확인:') WHERE quest_set_id = 98 AND order_index = 9;
UPDATE quest SET hint = REPLACE(hint, '\\n확인:', '

확인:') WHERE quest_set_id = 98 AND order_index = 10;
UPDATE quest SET hint = REPLACE(hint, '\\n확인:', '

확인:') WHERE quest_set_id = 98 AND order_index = 11;
UPDATE quest SET hint = REPLACE(hint, '\\n확인:', '

확인:') WHERE quest_set_id = 98 AND order_index = 12;
UPDATE quest SET hint = REPLACE(hint, '\\n확인:', '

확인:') WHERE quest_set_id = 99 AND order_index = 8;
UPDATE quest SET hint = REPLACE(hint, '\\n확인:', '

확인:') WHERE quest_set_id = 99 AND order_index = 9;
UPDATE quest SET hint = REPLACE(hint, '\\n확인:', '

확인:') WHERE quest_set_id = 99 AND order_index = 10;
UPDATE quest SET hint = REPLACE(hint, '\\n확인:', '

확인:') WHERE quest_set_id = 99 AND order_index = 11;
UPDATE quest SET hint = REPLACE(hint, '\\n확인:', '

확인:') WHERE quest_set_id = 99 AND order_index = 12;
UPDATE quest SET hint = REPLACE(hint, '\\n확인:', '

확인:') WHERE quest_set_id = 100 AND order_index = 10;
UPDATE quest SET hint = REPLACE(hint, '\\n확인:', '

확인:') WHERE quest_set_id = 100 AND order_index = 11;
UPDATE quest SET hint = REPLACE(hint, '\\n확인:', '

확인:') WHERE quest_set_id = 102 AND order_index = 8;
UPDATE quest SET hint = REPLACE(hint, '\\n확인:', '

확인:') WHERE quest_set_id = 102 AND order_index = 9;
UPDATE quest SET hint = REPLACE(hint, '\\n확인:', '

확인:') WHERE quest_set_id = 102 AND order_index = 11;
UPDATE quest SET hint = REPLACE(hint, '\\n확인:', '

확인:') WHERE quest_set_id = 102 AND order_index = 12;
UPDATE quest SET hint = REPLACE(hint, '\\n확인:', '

확인:') WHERE quest_set_id = 103 AND order_index = 9;
UPDATE quest SET hint = REPLACE(hint, '\\n확인:', '

확인:') WHERE quest_set_id = 103 AND order_index = 10;
UPDATE quest SET hint = REPLACE(hint, '\\n확인:', '

확인:') WHERE quest_set_id = 103 AND order_index = 11;
UPDATE quest SET hint = REPLACE(hint, '\\n확인:', '

확인:') WHERE quest_set_id = 103 AND order_index = 12;
UPDATE quest SET hint = REPLACE(hint, '\\n확인:', '

확인:') WHERE quest_set_id = 104 AND order_index = 9;
UPDATE quest SET hint = REPLACE(hint, '\\n확인:', '

확인:') WHERE quest_set_id = 104 AND order_index = 10;
UPDATE quest SET hint = REPLACE(hint, '\\n확인:', '

확인:') WHERE quest_set_id = 104 AND order_index = 12;
UPDATE quest SET hint = REPLACE(hint, '\\n확인:', '

확인:') WHERE quest_set_id = 109 AND order_index = 8;
UPDATE quest SET hint = REPLACE(hint, '\\n확인:', '

확인:') WHERE quest_set_id = 109 AND order_index = 10;
UPDATE quest SET hint = REPLACE(hint, '\\n확인:', '

확인:') WHERE quest_set_id = 109 AND order_index = 11;
UPDATE quest SET hint = REPLACE(hint, '\\n확인:', '

확인:') WHERE quest_set_id = 112 AND order_index = 8;
UPDATE quest SET hint = REPLACE(hint, '\\n확인:', '

확인:') WHERE quest_set_id = 112 AND order_index = 9;
UPDATE quest SET hint = REPLACE(hint, '\\n확인:', '

확인:') WHERE quest_set_id = 112 AND order_index = 10;
UPDATE quest SET hint = REPLACE(hint, '\\n확인:', '

확인:') WHERE quest_set_id = 112 AND order_index = 11;
UPDATE quest SET hint = REPLACE(hint, '\\n확인:', '

확인:') WHERE quest_set_id = 112 AND order_index = 12;
UPDATE quest SET hint = REPLACE(hint, '\\n확인:', '

확인:') WHERE quest_set_id = 113 AND order_index = 8;
UPDATE quest SET hint = REPLACE(hint, '\\n확인:', '

확인:') WHERE quest_set_id = 113 AND order_index = 9;
UPDATE quest SET hint = REPLACE(hint, '\\n확인:', '

확인:') WHERE quest_set_id = 113 AND order_index = 10;
UPDATE quest SET hint = REPLACE(hint, '\\n확인:', '

확인:') WHERE quest_set_id = 113 AND order_index = 12;
UPDATE quest SET description = CONCAT('MariaDB 기본 설정(엄격 모드)에서 ', description) WHERE quest_set_id = 164 AND order_index = 5 AND description NOT LIKE 'MariaDB 기본 설정(엄격 모드)에서 %';
UPDATE quest SET description = CONCAT('MariaDB 기본 설정(엄격 모드)에서 ', description) WHERE quest_set_id = 164 AND order_index = 6 AND description NOT LIKE 'MariaDB 기본 설정(엄격 모드)에서 %';
UPDATE quest SET description = CONCAT('MariaDB 기본 설정(엄격 모드)에서 ', description) WHERE quest_set_id = 164 AND order_index = 7 AND description NOT LIKE 'MariaDB 기본 설정(엄격 모드)에서 %';
UPDATE quest SET description = CONCAT('MariaDB 기본 설정(엄격 모드)에서 ', description) WHERE quest_set_id = 164 AND order_index = 13 AND description NOT LIKE 'MariaDB 기본 설정(엄격 모드)에서 %';
UPDATE quest SET description = CONCAT('MariaDB 기본 설정(엄격 모드)에서 ', description) WHERE quest_set_id = 159 AND order_index = 3 AND description NOT LIKE 'MariaDB 기본 설정(엄격 모드)에서 %';
UPDATE quest SET description = '`pull.rebase` 를 `false`(병합)로 정해 둔 저장소에서, 내 커밋이 있고 원격에 새 커밋이 있을 때 `git pull` 과 `git pull --rebase` 의 차이로 알맞은 것은 무엇일까요?' WHERE quest_set_id = 155 AND order_index = 12 AND kind = 'choice';
UPDATE quest SET choices = REPLACE(choices, '(`2:abc`)', '(`1:1` 처럼)') WHERE quest_set_id = 185 AND order_index = 4 AND kind = 'choice';
