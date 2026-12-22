-- 관측 분야: 새로 나뉜 분야 채우기 6차 세트(1500~1514)를 단원 안 자리에 놓는다 (2026-12-17). 앞 2026-12-17_unit_fill_order_observability_5.sql 뒤에 온다.
-- 세트 마이그레이션(2026-11-19_gap_setNNNN.sql)이 단원 140~158 을 만드는 2026-12-15_middleware_split.sql 보다 이름순으로 앞이라 단원도 여기서 다시 넣는다. 분야 전체를 절댓값으로 적어 다시 실행해도 결과가 같다.
UPDATE quest_set SET display_order = 100, unit_id = (SELECT id FROM unit WHERE id = 144) WHERE id = 57;
UPDATE quest_set SET display_order = 101, unit_id = (SELECT id FROM unit WHERE id = 144) WHERE id = 1215;
UPDATE quest_set SET display_order = 102, unit_id = (SELECT id FROM unit WHERE id = 144) WHERE id = 1231;
UPDATE quest_set SET display_order = 103, unit_id = (SELECT id FROM unit WHERE id = 144) WHERE id = 1452;
UPDATE quest_set SET display_order = 104, unit_id = (SELECT id FROM unit WHERE id = 144) WHERE id = 1463;
UPDATE quest_set SET display_order = 105, unit_id = (SELECT id FROM unit WHERE id = 144) WHERE id = 1474;
UPDATE quest_set SET display_order = 106, unit_id = (SELECT id FROM unit WHERE id = 144) WHERE id = 1498;
UPDATE quest_set SET display_order = 107, unit_id = (SELECT id FROM unit WHERE id = 145) WHERE id = 90;
UPDATE quest_set SET display_order = 108, unit_id = (SELECT id FROM unit WHERE id = 145) WHERE id = 1052;
UPDATE quest_set SET display_order = 109, unit_id = (SELECT id FROM unit WHERE id = 145) WHERE id = 103;
UPDATE quest_set SET display_order = 110, unit_id = (SELECT id FROM unit WHERE id = 145) WHERE id = 1218;
UPDATE quest_set SET display_order = 111, unit_id = (SELECT id FROM unit WHERE id = 145) WHERE id = 74;
UPDATE quest_set SET display_order = 112, unit_id = (SELECT id FROM unit WHERE id = 145) WHERE id = 88;
UPDATE quest_set SET display_order = 113, unit_id = (SELECT id FROM unit WHERE id = 145) WHERE id = 1216;
UPDATE quest_set SET display_order = 114, unit_id = (SELECT id FROM unit WHERE id = 145) WHERE id = 1462;
UPDATE quest_set SET display_order = 115, unit_id = (SELECT id FROM unit WHERE id = 145) WHERE id = 1486;
UPDATE quest_set SET display_order = 116, unit_id = (SELECT id FROM unit WHERE id = 145) WHERE id = 1509;
UPDATE quest_set SET display_order = 117, unit_id = (SELECT id FROM unit WHERE id = 146) WHERE id = 104;
UPDATE quest_set SET display_order = 118, unit_id = (SELECT id FROM unit WHERE id = 146) WHERE id = 1217;
UPDATE quest_set SET display_order = 119, unit_id = (SELECT id FROM unit WHERE id = 146) WHERE id = 1219;
UPDATE quest_set SET display_order = 120, unit_id = (SELECT id FROM unit WHERE id = 146) WHERE id = 1453;
UPDATE quest_set SET display_order = 121, unit_id = (SELECT id FROM unit WHERE id = 146) WHERE id = 1475;
UPDATE quest_set SET display_order = 122, unit_id = (SELECT id FROM unit WHERE id = 146) WHERE id = 1508;
