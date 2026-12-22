-- 로드밸런서 분야: 새로 나뉜 분야 채우기 6차 세트(1500~1514)를 단원 안 자리에 놓는다 (2026-12-17). 앞 2026-12-17_unit_fill_order_loadbalancer_5.sql 뒤에 온다.
-- 세트 마이그레이션(2026-11-19_gap_setNNNN.sql)이 단원 140~158 을 만드는 2026-12-15_middleware_split.sql 보다 이름순으로 앞이라 단원도 여기서 다시 넣는다. 분야 전체를 절댓값으로 적어 다시 실행해도 결과가 같다.
UPDATE quest_set SET display_order = 90, unit_id = (SELECT id FROM unit WHERE id = 140) WHERE id = 51;
UPDATE quest_set SET display_order = 91, unit_id = (SELECT id FROM unit WHERE id = 140) WHERE id = 1450;
UPDATE quest_set SET display_order = 92, unit_id = (SELECT id FROM unit WHERE id = 140) WHERE id = 1484;
UPDATE quest_set SET display_order = 93, unit_id = (SELECT id FROM unit WHERE id = 140) WHERE id = 1496;
UPDATE quest_set SET display_order = 94, unit_id = (SELECT id FROM unit WHERE id = 140) WHERE id = 63;
UPDATE quest_set SET display_order = 95, unit_id = (SELECT id FROM unit WHERE id = 141) WHERE id = 72;
UPDATE quest_set SET display_order = 96, unit_id = (SELECT id FROM unit WHERE id = 141) WHERE id = 84;
UPDATE quest_set SET display_order = 97, unit_id = (SELECT id FROM unit WHERE id = 141) WHERE id = 1023;
UPDATE quest_set SET display_order = 98, unit_id = (SELECT id FROM unit WHERE id = 141) WHERE id = 1025;
UPDATE quest_set SET display_order = 99, unit_id = (SELECT id FROM unit WHERE id = 141) WHERE id = 1225;
UPDATE quest_set SET display_order = 100, unit_id = (SELECT id FROM unit WHERE id = 141) WHERE id = 1472;
UPDATE quest_set SET display_order = 101, unit_id = (SELECT id FROM unit WHERE id = 141) WHERE id = 1507;
UPDATE quest_set SET display_order = 102, unit_id = (SELECT id FROM unit WHERE id = 141) WHERE id = 1227;
UPDATE quest_set SET display_order = 103, unit_id = (SELECT id FROM unit WHERE id = 142) WHERE id = 766;
UPDATE quest_set SET display_order = 104, unit_id = (SELECT id FROM unit WHERE id = 142) WHERE id = 1460;
UPDATE quest_set SET display_order = 105, unit_id = (SELECT id FROM unit WHERE id = 142) WHERE id = 1461;
UPDATE quest_set SET display_order = 106, unit_id = (SELECT id FROM unit WHERE id = 142) WHERE id = 1485;
UPDATE quest_set SET display_order = 107, unit_id = (SELECT id FROM unit WHERE id = 142) WHERE id = 1505;
UPDATE quest_set SET display_order = 108, unit_id = (SELECT id FROM unit WHERE id = 142) WHERE id = 70;
UPDATE quest_set SET display_order = 109, unit_id = (SELECT id FROM unit WHERE id = 142) WHERE id = 92;
UPDATE quest_set SET display_order = 110, unit_id = (SELECT id FROM unit WHERE id = 143) WHERE id = 98;
UPDATE quest_set SET display_order = 111, unit_id = (SELECT id FROM unit WHERE id = 143) WHERE id = 1226;
UPDATE quest_set SET display_order = 112, unit_id = (SELECT id FROM unit WHERE id = 143) WHERE id = 1451;
UPDATE quest_set SET display_order = 113, unit_id = (SELECT id FROM unit WHERE id = 143) WHERE id = 1473;
UPDATE quest_set SET display_order = 114, unit_id = (SELECT id FROM unit WHERE id = 143) WHERE id = 1497;
UPDATE quest_set SET display_order = 115, unit_id = (SELECT id FROM unit WHERE id = 143) WHERE id = 1506;
