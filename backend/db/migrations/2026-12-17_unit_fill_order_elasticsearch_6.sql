-- Elasticsearch 분야: 새로 나뉜 분야 채우기 6차 세트(1500~1514)를 단원 안 자리에 놓는다 (2026-12-17). 앞 2026-12-17_unit_fill_order_elasticsearch_5.sql 뒤에 온다.
-- 세트 마이그레이션(2026-11-19_gap_setNNNN.sql)이 단원 140~158 을 만드는 2026-12-15_middleware_split.sql 보다 이름순으로 앞이라 단원도 여기서 다시 넣는다. 분야 전체를 절댓값으로 적어 다시 실행해도 결과가 같다.
UPDATE quest_set SET display_order = 124, unit_id = (SELECT id FROM unit WHERE id = 152) WHERE id = 62;
UPDATE quest_set SET display_order = 125, unit_id = (SELECT id FROM unit WHERE id = 152) WHERE id = 1210;
UPDATE quest_set SET display_order = 126, unit_id = (SELECT id FROM unit WHERE id = 152) WHERE id = 112;
UPDATE quest_set SET display_order = 127, unit_id = (SELECT id FROM unit WHERE id = 152) WHERE id = 1213;
UPDATE quest_set SET display_order = 128, unit_id = (SELECT id FROM unit WHERE id = 152) WHERE id = 1214;
UPDATE quest_set SET display_order = 129, unit_id = (SELECT id FROM unit WHERE id = 152) WHERE id = 1466;
UPDATE quest_set SET display_order = 130, unit_id = (SELECT id FROM unit WHERE id = 152) WHERE id = 1476;
UPDATE quest_set SET display_order = 131, unit_id = (SELECT id FROM unit WHERE id = 152) WHERE id = 1499;
UPDATE quest_set SET display_order = 132, unit_id = (SELECT id FROM unit WHERE id = 153) WHERE id = 71;
UPDATE quest_set SET display_order = 133, unit_id = (SELECT id FROM unit WHERE id = 153) WHERE id = 1019;
UPDATE quest_set SET display_order = 134, unit_id = (SELECT id FROM unit WHERE id = 153) WHERE id = 76;
UPDATE quest_set SET display_order = 135, unit_id = (SELECT id FROM unit WHERE id = 153) WHERE id = 1211;
UPDATE quest_set SET display_order = 136, unit_id = (SELECT id FROM unit WHERE id = 153) WHERE id = 1457;
UPDATE quest_set SET display_order = 137, unit_id = (SELECT id FROM unit WHERE id = 153) WHERE id = 1487;
UPDATE quest_set SET display_order = 138, unit_id = (SELECT id FROM unit WHERE id = 153) WHERE id = 1511;
UPDATE quest_set SET display_order = 139, unit_id = (SELECT id FROM unit WHERE id = 153) WHERE id = 1467;
UPDATE quest_set SET display_order = 140, unit_id = (SELECT id FROM unit WHERE id = 153) WHERE id = 1115;
UPDATE quest_set SET display_order = 141, unit_id = (SELECT id FROM unit WHERE id = 154) WHERE id = 113;
UPDATE quest_set SET display_order = 142, unit_id = (SELECT id FROM unit WHERE id = 154) WHERE id = 1212;
UPDATE quest_set SET display_order = 143, unit_id = (SELECT id FROM unit WHERE id = 154) WHERE id = 1230;
UPDATE quest_set SET display_order = 144, unit_id = (SELECT id FROM unit WHERE id = 154) WHERE id = 1456;
UPDATE quest_set SET display_order = 145, unit_id = (SELECT id FROM unit WHERE id = 154) WHERE id = 1477;
UPDATE quest_set SET display_order = 146, unit_id = (SELECT id FROM unit WHERE id = 154) WHERE id = 1510;
