-- 메시지 큐 분야: 새로 나뉜 분야 채우기 1차 세트(1450~1459)를 단원 안 자리에 놓는다 (2026-12-17, 사용자: "분야 내용이 많이 안채워진거 같은데 채워주도록해").
-- 세트 마이그레이션(2026-11-19_gap_setNNNN.sql)이 단원 140~158 을 만드는 2026-12-15_middleware_split.sql 보다 이름순으로 앞이라 단원도 여기서 다시 넣는다.
-- 분야 전체를 절댓값(순서·단원)으로 적어 다시 실행해도 결과가 같다. 2026-12-16_unit_gap_order_* 뒤에 온다.
UPDATE quest_set SET display_order = 107, unit_id = (SELECT id FROM unit WHERE id = 147) WHERE id = 58;
UPDATE quest_set SET display_order = 108, unit_id = (SELECT id FROM unit WHERE id = 147) WHERE id = 1350;
UPDATE quest_set SET display_order = 109, unit_id = (SELECT id FROM unit WHERE id = 147) WHERE id = 101;
UPDATE quest_set SET display_order = 110, unit_id = (SELECT id FROM unit WHERE id = 147) WHERE id = 1203;
UPDATE quest_set SET display_order = 111, unit_id = (SELECT id FROM unit WHERE id = 147) WHERE id = 66;
UPDATE quest_set SET display_order = 112, unit_id = (SELECT id FROM unit WHERE id = 147) WHERE id = 1368;
UPDATE quest_set SET display_order = 113, unit_id = (SELECT id FROM unit WHERE id = 147) WHERE id = 86;
UPDATE quest_set SET display_order = 114, unit_id = (SELECT id FROM unit WHERE id = 148) WHERE id = 67;
UPDATE quest_set SET display_order = 115, unit_id = (SELECT id FROM unit WHERE id = 148) WHERE id = 89;
UPDATE quest_set SET display_order = 116, unit_id = (SELECT id FROM unit WHERE id = 148) WHERE id = 1015;
UPDATE quest_set SET display_order = 117, unit_id = (SELECT id FROM unit WHERE id = 148) WHERE id = 1209;
UPDATE quest_set SET display_order = 118, unit_id = (SELECT id FROM unit WHERE id = 148) WHERE id = 1204;
UPDATE quest_set SET display_order = 119, unit_id = (SELECT id FROM unit WHERE id = 148) WHERE id = 1206;
UPDATE quest_set SET display_order = 120, unit_id = (SELECT id FROM unit WHERE id = 149) WHERE id = 1012;
UPDATE quest_set SET display_order = 121, unit_id = (SELECT id FROM unit WHERE id = 149) WHERE id = 1040;
UPDATE quest_set SET display_order = 122, unit_id = (SELECT id FROM unit WHERE id = 149) WHERE id = 1053;
UPDATE quest_set SET display_order = 123, unit_id = (SELECT id FROM unit WHERE id = 149) WHERE id = 1205;
UPDATE quest_set SET display_order = 124, unit_id = (SELECT id FROM unit WHERE id = 149) WHERE id = 1208;
UPDATE quest_set SET display_order = 125, unit_id = (SELECT id FROM unit WHERE id = 150) WHERE id = 68;
UPDATE quest_set SET display_order = 126, unit_id = (SELECT id FROM unit WHERE id = 150) WHERE id = 1123;
UPDATE quest_set SET display_order = 127, unit_id = (SELECT id FROM unit WHERE id = 150) WHERE id = 1110;
UPDATE quest_set SET display_order = 128, unit_id = (SELECT id FROM unit WHERE id = 150) WHERE id = 1202;
UPDATE quest_set SET display_order = 129, unit_id = (SELECT id FROM unit WHERE id = 150) WHERE id = 1207;
UPDATE quest_set SET display_order = 130, unit_id = (SELECT id FROM unit WHERE id = 151) WHERE id = 114;
UPDATE quest_set SET display_order = 131, unit_id = (SELECT id FROM unit WHERE id = 151) WHERE id = 1200;
UPDATE quest_set SET display_order = 132, unit_id = (SELECT id FROM unit WHERE id = 151) WHERE id = 73;
UPDATE quest_set SET display_order = 133, unit_id = (SELECT id FROM unit WHERE id = 151) WHERE id = 1007;
UPDATE quest_set SET display_order = 134, unit_id = (SELECT id FROM unit WHERE id = 151) WHERE id = 69;
UPDATE quest_set SET display_order = 135, unit_id = (SELECT id FROM unit WHERE id = 151) WHERE id = 1201;
UPDATE quest_set SET display_order = 136, unit_id = (SELECT id FROM unit WHERE id = 151) WHERE id = 1454;
UPDATE quest_set SET display_order = 137, unit_id = (SELECT id FROM unit WHERE id = 151) WHERE id = 1455;
