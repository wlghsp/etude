-- 관측 분야: 퀴즈로 배운 주제 바로 뒤에 맞는 쉬운 실습이 오도록 단원 안 순서를 다시 놓는다 (2026-12-16, 사용자: "아직 공개안한 분야들이 빈틈 작업 한적은 없으니").
-- 규칙은 2026-12-02 공개 분야 재배치와 같다(docs/STATE.md "실습 나눠 배치"). 분야 전체를 절댓값(순서·단원)으로 적어 다시 실행해도 결과가 같다.
-- 이름은 2026-12-16_system_design_reorder_16.sql 과 lab_ratio_* 뒤에 오게 지었다.
-- 2026-11-19_gap_set12NN.sql 은 2026-12-15_middleware_split.sql 보다 이름순으로 앞서 새 설치·운영 배포에서 단원이 NULL 로 들어간다. 여기서 단원을 다시 넣는다.
UPDATE quest_set SET display_order = 100, unit_id = (SELECT id FROM unit WHERE id = 144) WHERE id = 57;
UPDATE quest_set SET display_order = 101, unit_id = (SELECT id FROM unit WHERE id = 144) WHERE id = 1215;
UPDATE quest_set SET display_order = 102, unit_id = (SELECT id FROM unit WHERE id = 144) WHERE id = 1231;
UPDATE quest_set SET display_order = 103, unit_id = (SELECT id FROM unit WHERE id = 145) WHERE id = 90;
UPDATE quest_set SET display_order = 104, unit_id = (SELECT id FROM unit WHERE id = 145) WHERE id = 1052;
UPDATE quest_set SET display_order = 105, unit_id = (SELECT id FROM unit WHERE id = 145) WHERE id = 103;
UPDATE quest_set SET display_order = 106, unit_id = (SELECT id FROM unit WHERE id = 145) WHERE id = 1218;
UPDATE quest_set SET display_order = 107, unit_id = (SELECT id FROM unit WHERE id = 145) WHERE id = 74;
UPDATE quest_set SET display_order = 108, unit_id = (SELECT id FROM unit WHERE id = 145) WHERE id = 88;
UPDATE quest_set SET display_order = 109, unit_id = (SELECT id FROM unit WHERE id = 145) WHERE id = 1216;
UPDATE quest_set SET display_order = 110, unit_id = (SELECT id FROM unit WHERE id = 146) WHERE id = 104;
UPDATE quest_set SET display_order = 111, unit_id = (SELECT id FROM unit WHERE id = 146) WHERE id = 1217;
UPDATE quest_set SET display_order = 112, unit_id = (SELECT id FROM unit WHERE id = 146) WHERE id = 1219;
