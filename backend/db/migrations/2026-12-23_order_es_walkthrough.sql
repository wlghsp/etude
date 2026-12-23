-- Elasticsearch 분야 순서: 아직 배우지 않은 것을 먼저 쓰던 세트를 뒤로 옮기고 새 세트를 넣는다 (2026-12-23, 사용자: "점검 하시죠").
-- 매핑 손연습 앞에 REST 기본기(112)를, 분석기·점수를 다루는 76 을 단원 152 로, nested(1518)를 집계 뒤에 둔다.
-- 분야 전체를 절댓값(순서·단원)으로 적어 다시 실행해도 결과가 같다. 2026-12-22_* 순서 파일 뒤에 온다.
UPDATE quest_set SET display_order = 124, unit_id = (SELECT id FROM unit WHERE id = 152) WHERE id = 62;
UPDATE quest_set SET display_order = 125, unit_id = (SELECT id FROM unit WHERE id = 152) WHERE id = 112;
UPDATE quest_set SET display_order = 126, unit_id = (SELECT id FROM unit WHERE id = 152) WHERE id = 1210;
UPDATE quest_set SET display_order = 127, unit_id = (SELECT id FROM unit WHERE id = 152) WHERE id = 1466;
UPDATE quest_set SET display_order = 128, unit_id = (SELECT id FROM unit WHERE id = 152) WHERE id = 1213;
UPDATE quest_set SET display_order = 129, unit_id = (SELECT id FROM unit WHERE id = 152) WHERE id = 1214;
UPDATE quest_set SET display_order = 130, unit_id = (SELECT id FROM unit WHERE id = 152) WHERE id = 1518;
UPDATE quest_set SET display_order = 131, unit_id = (SELECT id FROM unit WHERE id = 152) WHERE id = 1499;
UPDATE quest_set SET display_order = 132, unit_id = (SELECT id FROM unit WHERE id = 152) WHERE id = 76;
UPDATE quest_set SET display_order = 133, unit_id = (SELECT id FROM unit WHERE id = 152) WHERE id = 1476;
UPDATE quest_set SET display_order = 134, unit_id = (SELECT id FROM unit WHERE id = 153) WHERE id = 71;
UPDATE quest_set SET display_order = 135, unit_id = (SELECT id FROM unit WHERE id = 153) WHERE id = 1019;
UPDATE quest_set SET display_order = 136, unit_id = (SELECT id FROM unit WHERE id = 153) WHERE id = 1211;
UPDATE quest_set SET display_order = 137, unit_id = (SELECT id FROM unit WHERE id = 153) WHERE id = 1115;
UPDATE quest_set SET display_order = 138, unit_id = (SELECT id FROM unit WHERE id = 153) WHERE id = 1457;
UPDATE quest_set SET display_order = 139, unit_id = (SELECT id FROM unit WHERE id = 153) WHERE id = 1467;
UPDATE quest_set SET display_order = 140, unit_id = (SELECT id FROM unit WHERE id = 153) WHERE id = 1487;
UPDATE quest_set SET display_order = 141, unit_id = (SELECT id FROM unit WHERE id = 153) WHERE id = 1511;
UPDATE quest_set SET display_order = 142, unit_id = (SELECT id FROM unit WHERE id = 154) WHERE id = 113;
UPDATE quest_set SET display_order = 143, unit_id = (SELECT id FROM unit WHERE id = 154) WHERE id = 1212;
UPDATE quest_set SET display_order = 144, unit_id = (SELECT id FROM unit WHERE id = 154) WHERE id = 1230;
UPDATE quest_set SET display_order = 145, unit_id = (SELECT id FROM unit WHERE id = 154) WHERE id = 1456;
UPDATE quest_set SET display_order = 146, unit_id = (SELECT id FROM unit WHERE id = 154) WHERE id = 1477;
UPDATE quest_set SET display_order = 147, unit_id = (SELECT id FROM unit WHERE id = 154) WHERE id = 1510;
