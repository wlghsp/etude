-- 배포 파이프라인 분야: 퀴즈로 배운 주제 바로 뒤에 맞는 쉬운 실습이 오도록 단원 안 순서를 다시 놓는다 (2026-12-16, 사용자: "아직 공개안한 분야들이 빈틈 작업 한적은 없으니").
-- 규칙은 2026-12-02 공개 분야 재배치와 같다(docs/STATE.md "실습 나눠 배치"). 분야 전체를 절댓값(순서·단원)으로 적어 다시 실행해도 결과가 같다.
-- 이름은 2026-12-16_system_design_reorder_16.sql 과 lab_ratio_* 뒤에 오게 지었다.
-- 2026-11-19_gap_set12NN.sql 은 2026-12-15_middleware_split.sql 보다 이름순으로 앞서 새 설치·운영 배포에서 단원이 NULL 로 들어간다. 여기서 단원을 다시 넣는다.
UPDATE quest_set SET display_order = 131, unit_id = (SELECT id FROM unit WHERE id = 155) WHERE id = 64;
UPDATE quest_set SET display_order = 132, unit_id = (SELECT id FROM unit WHERE id = 155) WHERE id = 1220;
UPDATE quest_set SET display_order = 133, unit_id = (SELECT id FROM unit WHERE id = 155) WHERE id = 93;
UPDATE quest_set SET display_order = 134, unit_id = (SELECT id FROM unit WHERE id = 155) WHERE id = 82;
UPDATE quest_set SET display_order = 135, unit_id = (SELECT id FROM unit WHERE id = 155) WHERE id = 1223;
UPDATE quest_set SET display_order = 136, unit_id = (SELECT id FROM unit WHERE id = 156) WHERE id = 1041;
UPDATE quest_set SET display_order = 137, unit_id = (SELECT id FROM unit WHERE id = 156) WHERE id = 1109;
UPDATE quest_set SET display_order = 138, unit_id = (SELECT id FROM unit WHERE id = 156) WHERE id = 1125;
UPDATE quest_set SET display_order = 139, unit_id = (SELECT id FROM unit WHERE id = 156) WHERE id = 1224;
UPDATE quest_set SET display_order = 140, unit_id = (SELECT id FROM unit WHERE id = 157) WHERE id = 110;
UPDATE quest_set SET display_order = 141, unit_id = (SELECT id FROM unit WHERE id = 157) WHERE id = 111;
UPDATE quest_set SET display_order = 142, unit_id = (SELECT id FROM unit WHERE id = 157) WHERE id = 1008;
UPDATE quest_set SET display_order = 143, unit_id = (SELECT id FROM unit WHERE id = 157) WHERE id = 1050;
UPDATE quest_set SET display_order = 144, unit_id = (SELECT id FROM unit WHERE id = 157) WHERE id = 1222;
UPDATE quest_set SET display_order = 145, unit_id = (SELECT id FROM unit WHERE id = 158) WHERE id = 116;
UPDATE quest_set SET display_order = 146, unit_id = (SELECT id FROM unit WHERE id = 158) WHERE id = 1221;
UPDATE quest_set SET display_order = 147, unit_id = (SELECT id FROM unit WHERE id = 158) WHERE id = 1232;
