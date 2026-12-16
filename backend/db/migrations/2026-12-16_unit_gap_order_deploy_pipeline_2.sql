-- 배포 파이프라인 분야: 빈틈 2차 — 맞는 실습이 없던 퀴즈 바로 뒤에 새 쉬운 실습(1367~1371)을 놓는다 (2026-12-16). 앞 순서 파일 뒤에 온다.
-- 분야 전체를 절댓값(순서·단원)으로 적어 다시 실행해도 결과가 같다.
UPDATE quest_set SET display_order = 131, unit_id = (SELECT id FROM unit WHERE id = 155) WHERE id = 64;
UPDATE quest_set SET display_order = 132, unit_id = (SELECT id FROM unit WHERE id = 155) WHERE id = 1220;
UPDATE quest_set SET display_order = 133, unit_id = (SELECT id FROM unit WHERE id = 155) WHERE id = 93;
UPDATE quest_set SET display_order = 134, unit_id = (SELECT id FROM unit WHERE id = 155) WHERE id = 82;
UPDATE quest_set SET display_order = 135, unit_id = (SELECT id FROM unit WHERE id = 155) WHERE id = 1367;
UPDATE quest_set SET display_order = 136, unit_id = (SELECT id FROM unit WHERE id = 155) WHERE id = 1223;
UPDATE quest_set SET display_order = 137, unit_id = (SELECT id FROM unit WHERE id = 156) WHERE id = 1041;
UPDATE quest_set SET display_order = 138, unit_id = (SELECT id FROM unit WHERE id = 156) WHERE id = 1109;
UPDATE quest_set SET display_order = 139, unit_id = (SELECT id FROM unit WHERE id = 156) WHERE id = 1125;
UPDATE quest_set SET display_order = 140, unit_id = (SELECT id FROM unit WHERE id = 156) WHERE id = 1224;
UPDATE quest_set SET display_order = 141, unit_id = (SELECT id FROM unit WHERE id = 157) WHERE id = 110;
UPDATE quest_set SET display_order = 142, unit_id = (SELECT id FROM unit WHERE id = 157) WHERE id = 111;
UPDATE quest_set SET display_order = 143, unit_id = (SELECT id FROM unit WHERE id = 157) WHERE id = 1008;
UPDATE quest_set SET display_order = 144, unit_id = (SELECT id FROM unit WHERE id = 157) WHERE id = 1050;
UPDATE quest_set SET display_order = 145, unit_id = (SELECT id FROM unit WHERE id = 157) WHERE id = 1222;
UPDATE quest_set SET display_order = 146, unit_id = (SELECT id FROM unit WHERE id = 158) WHERE id = 116;
UPDATE quest_set SET display_order = 147, unit_id = (SELECT id FROM unit WHERE id = 158) WHERE id = 1221;
UPDATE quest_set SET display_order = 148, unit_id = (SELECT id FROM unit WHERE id = 158) WHERE id = 1232;
