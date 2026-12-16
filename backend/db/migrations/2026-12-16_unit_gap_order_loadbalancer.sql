-- 로드밸런서 분야: 퀴즈로 배운 주제 바로 뒤에 맞는 쉬운 실습이 오도록 단원 안 순서를 다시 놓는다 (2026-12-16, 사용자: "아직 공개안한 분야들이 빈틈 작업 한적은 없으니").
-- 규칙은 2026-12-02 공개 분야 재배치와 같다(docs/STATE.md "실습 나눠 배치"). 분야 전체를 절댓값(순서·단원)으로 적어 다시 실행해도 결과가 같다.
-- 이름은 2026-12-16_system_design_reorder_16.sql 과 lab_ratio_* 뒤에 오게 지었다.
-- 2026-11-19_gap_set12NN.sql 은 2026-12-15_middleware_split.sql 보다 이름순으로 앞서 새 설치·운영 배포에서 단원이 NULL 로 들어간다. 여기서 단원을 다시 넣는다.
UPDATE quest_set SET display_order = 90, unit_id = (SELECT id FROM unit WHERE id = 140) WHERE id = 51;
UPDATE quest_set SET display_order = 91, unit_id = (SELECT id FROM unit WHERE id = 140) WHERE id = 63;
UPDATE quest_set SET display_order = 92, unit_id = (SELECT id FROM unit WHERE id = 141) WHERE id = 72;
UPDATE quest_set SET display_order = 93, unit_id = (SELECT id FROM unit WHERE id = 141) WHERE id = 84;
UPDATE quest_set SET display_order = 94, unit_id = (SELECT id FROM unit WHERE id = 141) WHERE id = 1023;
UPDATE quest_set SET display_order = 95, unit_id = (SELECT id FROM unit WHERE id = 141) WHERE id = 1025;
UPDATE quest_set SET display_order = 96, unit_id = (SELECT id FROM unit WHERE id = 141) WHERE id = 1225;
UPDATE quest_set SET display_order = 97, unit_id = (SELECT id FROM unit WHERE id = 141) WHERE id = 1227;
UPDATE quest_set SET display_order = 98, unit_id = (SELECT id FROM unit WHERE id = 142) WHERE id = 766;
UPDATE quest_set SET display_order = 99, unit_id = (SELECT id FROM unit WHERE id = 142) WHERE id = 70;
UPDATE quest_set SET display_order = 100, unit_id = (SELECT id FROM unit WHERE id = 142) WHERE id = 92;
UPDATE quest_set SET display_order = 101, unit_id = (SELECT id FROM unit WHERE id = 143) WHERE id = 98;
UPDATE quest_set SET display_order = 102, unit_id = (SELECT id FROM unit WHERE id = 143) WHERE id = 1226;
