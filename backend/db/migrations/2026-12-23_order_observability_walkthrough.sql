-- 관측 분야 순서: 아직 배우지 않은 것을 먼저 쓰던 세트를 뒤로 옮기고 새 세트를 넣는다 (2026-12-23, 사용자: "점검 하시죠").
-- 메트릭 첫걸음(1516)과 /metrics 읽기를 분위수 계산 앞으로, SLO 첫걸음(1519)을 소진 속도 알림 앞에, Kafka·Elasticsearch 가 섞인 74·88 을 단원 끝에 둔다.
-- 분야 전체를 절댓값(순서·단원)으로 적어 다시 실행해도 결과가 같다. 2026-12-22_* 순서 파일 뒤에 온다.
UPDATE quest_set SET display_order = 100, unit_id = (SELECT id FROM unit WHERE id = 144) WHERE id = 57;
UPDATE quest_set SET display_order = 101, unit_id = (SELECT id FROM unit WHERE id = 144) WHERE id = 1516;
UPDATE quest_set SET display_order = 102, unit_id = (SELECT id FROM unit WHERE id = 144) WHERE id = 1452;
UPDATE quest_set SET display_order = 103, unit_id = (SELECT id FROM unit WHERE id = 144) WHERE id = 1498;
UPDATE quest_set SET display_order = 104, unit_id = (SELECT id FROM unit WHERE id = 144) WHERE id = 1474;
UPDATE quest_set SET display_order = 105, unit_id = (SELECT id FROM unit WHERE id = 144) WHERE id = 1215;
UPDATE quest_set SET display_order = 106, unit_id = (SELECT id FROM unit WHERE id = 144) WHERE id = 1463;
UPDATE quest_set SET display_order = 107, unit_id = (SELECT id FROM unit WHERE id = 144) WHERE id = 1231;
UPDATE quest_set SET display_order = 108, unit_id = (SELECT id FROM unit WHERE id = 145) WHERE id = 90;
UPDATE quest_set SET display_order = 109, unit_id = (SELECT id FROM unit WHERE id = 145) WHERE id = 1052;
UPDATE quest_set SET display_order = 110, unit_id = (SELECT id FROM unit WHERE id = 145) WHERE id = 103;
UPDATE quest_set SET display_order = 111, unit_id = (SELECT id FROM unit WHERE id = 145) WHERE id = 1216;
UPDATE quest_set SET display_order = 112, unit_id = (SELECT id FROM unit WHERE id = 145) WHERE id = 1462;
UPDATE quest_set SET display_order = 113, unit_id = (SELECT id FROM unit WHERE id = 145) WHERE id = 1519;
UPDATE quest_set SET display_order = 114, unit_id = (SELECT id FROM unit WHERE id = 145) WHERE id = 1218;
UPDATE quest_set SET display_order = 115, unit_id = (SELECT id FROM unit WHERE id = 145) WHERE id = 1486;
UPDATE quest_set SET display_order = 116, unit_id = (SELECT id FROM unit WHERE id = 145) WHERE id = 1509;
UPDATE quest_set SET display_order = 117, unit_id = (SELECT id FROM unit WHERE id = 145) WHERE id = 74;
UPDATE quest_set SET display_order = 118, unit_id = (SELECT id FROM unit WHERE id = 145) WHERE id = 88;
UPDATE quest_set SET display_order = 119, unit_id = (SELECT id FROM unit WHERE id = 146) WHERE id = 104;
UPDATE quest_set SET display_order = 120, unit_id = (SELECT id FROM unit WHERE id = 146) WHERE id = 1217;
UPDATE quest_set SET display_order = 121, unit_id = (SELECT id FROM unit WHERE id = 146) WHERE id = 1219;
UPDATE quest_set SET display_order = 122, unit_id = (SELECT id FROM unit WHERE id = 146) WHERE id = 1453;
UPDATE quest_set SET display_order = 123, unit_id = (SELECT id FROM unit WHERE id = 146) WHERE id = 1475;
UPDATE quest_set SET display_order = 124, unit_id = (SELECT id FROM unit WHERE id = 146) WHERE id = 1508;
