-- 배포 파이프라인 분야 순서: 아직 배우지 않은 것을 먼저 쓰던 세트를 뒤로 옮기고 새 세트를 넣는다 (2026-12-23, 사용자: "점검 하시죠").
-- 첫 워크플로(1517)와 CI 손연습을 GitOps·배포 전략 앞으로 모은다.
-- 분야 전체를 절댓값(순서·단원)으로 적어 다시 실행해도 결과가 같다. 2026-12-22_* 순서 파일 뒤에 온다.
UPDATE quest_set SET display_order = 131, unit_id = (SELECT id FROM unit WHERE id = 155) WHERE id = 64;
UPDATE quest_set SET display_order = 132, unit_id = (SELECT id FROM unit WHERE id = 155) WHERE id = 1517;
UPDATE quest_set SET display_order = 133, unit_id = (SELECT id FROM unit WHERE id = 155) WHERE id = 1220;
UPDATE quest_set SET display_order = 134, unit_id = (SELECT id FROM unit WHERE id = 155) WHERE id = 1459;
UPDATE quest_set SET display_order = 135, unit_id = (SELECT id FROM unit WHERE id = 155) WHERE id = 1478;
UPDATE quest_set SET display_order = 136, unit_id = (SELECT id FROM unit WHERE id = 155) WHERE id = 1494;
UPDATE quest_set SET display_order = 137, unit_id = (SELECT id FROM unit WHERE id = 155) WHERE id = 1514;
UPDATE quest_set SET display_order = 138, unit_id = (SELECT id FROM unit WHERE id = 155) WHERE id = 82;
UPDATE quest_set SET display_order = 139, unit_id = (SELECT id FROM unit WHERE id = 155) WHERE id = 93;
UPDATE quest_set SET display_order = 140, unit_id = (SELECT id FROM unit WHERE id = 155) WHERE id = 1367;
UPDATE quest_set SET display_order = 141, unit_id = (SELECT id FROM unit WHERE id = 155) WHERE id = 1223;
UPDATE quest_set SET display_order = 142, unit_id = (SELECT id FROM unit WHERE id = 156) WHERE id = 1041;
UPDATE quest_set SET display_order = 143, unit_id = (SELECT id FROM unit WHERE id = 156) WHERE id = 1109;
UPDATE quest_set SET display_order = 144, unit_id = (SELECT id FROM unit WHERE id = 156) WHERE id = 1125;
UPDATE quest_set SET display_order = 145, unit_id = (SELECT id FROM unit WHERE id = 156) WHERE id = 1468;
UPDATE quest_set SET display_order = 146, unit_id = (SELECT id FROM unit WHERE id = 156) WHERE id = 1489;
UPDATE quest_set SET display_order = 147, unit_id = (SELECT id FROM unit WHERE id = 156) WHERE id = 1513;
UPDATE quest_set SET display_order = 148, unit_id = (SELECT id FROM unit WHERE id = 156) WHERE id = 1224;
UPDATE quest_set SET display_order = 149, unit_id = (SELECT id FROM unit WHERE id = 157) WHERE id = 110;
UPDATE quest_set SET display_order = 150, unit_id = (SELECT id FROM unit WHERE id = 157) WHERE id = 111;
UPDATE quest_set SET display_order = 151, unit_id = (SELECT id FROM unit WHERE id = 157) WHERE id = 1008;
UPDATE quest_set SET display_order = 152, unit_id = (SELECT id FROM unit WHERE id = 157) WHERE id = 1050;
UPDATE quest_set SET display_order = 153, unit_id = (SELECT id FROM unit WHERE id = 157) WHERE id = 1222;
UPDATE quest_set SET display_order = 154, unit_id = (SELECT id FROM unit WHERE id = 157) WHERE id = 1469;
UPDATE quest_set SET display_order = 155, unit_id = (SELECT id FROM unit WHERE id = 157) WHERE id = 1488;
UPDATE quest_set SET display_order = 156, unit_id = (SELECT id FROM unit WHERE id = 157) WHERE id = 1495;
UPDATE quest_set SET display_order = 157, unit_id = (SELECT id FROM unit WHERE id = 158) WHERE id = 116;
UPDATE quest_set SET display_order = 158, unit_id = (SELECT id FROM unit WHERE id = 158) WHERE id = 1221;
UPDATE quest_set SET display_order = 159, unit_id = (SELECT id FROM unit WHERE id = 158) WHERE id = 1232;
UPDATE quest_set SET display_order = 160, unit_id = (SELECT id FROM unit WHERE id = 158) WHERE id = 1458;
UPDATE quest_set SET display_order = 161, unit_id = (SELECT id FROM unit WHERE id = 158) WHERE id = 1479;
UPDATE quest_set SET display_order = 162, unit_id = (SELECT id FROM unit WHERE id = 158) WHERE id = 1512;
