-- 새 분야 "시스템 설계"의 단원 8개 (docs/specs/spec_system_design_category.md).
-- 분야 설정 행이 없으면 공개로 취급되므로, 세트보다 먼저 비공개 행을 넣는다. 공개는 사용자가 운영에서 category_setting 으로 정한다.
-- 파일 이름을 gap_set000 으로 둔 것은 이 분야 세트 마이그레이션(2026-11-19_gap_setNNN.sql)보다 먼저 적용되게 하려는 것이다
-- (quest_set.unit_id 가 unit(id) 를 참조하고, 비공개 행도 세트보다 먼저 있어야 한다).
-- 여러 번 실행해도 결과가 같다 (단원은 id 가 없을 때만 넣고, 비공개 행은 이미 있으면 건드리지 않는다).
INSERT INTO category_setting (category, is_public) VALUES ('시스템 설계', FALSE) ON DUPLICATE KEY UPDATE category = category;
INSERT INTO unit (id, category, title, display_order) SELECT 75, '시스템 설계', '어림 계산과 병목', 10 FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM unit WHERE id = 75);
INSERT INTO unit (id, category, title, display_order) SELECT 76, '시스템 설계', '캐시', 20 FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM unit WHERE id = 76);
INSERT INTO unit (id, category, title, display_order) SELECT 77, '시스템 설계', '비동기와 큐', 30 FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM unit WHERE id = 77);
INSERT INTO unit (id, category, title, display_order) SELECT 78, '시스템 설계', '수평 확장과 상태', 40 FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM unit WHERE id = 78);
INSERT INTO unit (id, category, title, display_order) SELECT 79, '시스템 설계', '데이터 확장과 일관성', 50 FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM unit WHERE id = 79);
INSERT INTO unit (id, category, title, display_order) SELECT 80, '시스템 설계', '장애 격리와 회복', 60 FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM unit WHERE id = 80);
INSERT INTO unit (id, category, title, display_order) SELECT 81, '시스템 설계', '운영을 위한 설계', 70 FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM unit WHERE id = 81);
INSERT INTO unit (id, category, title, display_order) SELECT 82, '시스템 설계', '작은 설계 종합', 80 FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM unit WHERE id = 82);
