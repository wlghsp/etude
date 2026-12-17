-- 새 분야 "SQL 튜닝"의 단원 9개 (docs/specs/spec_sql_tuning_category.md).
-- 분야 설정 행이 없으면 공개로 취급되므로, 세트보다 먼저 비공개 행을 넣는다. 공개는 사용자가 운영에서 category_setting 으로 정한다.
-- 파일 이름을 gap_set000 으로 둔 것은 이 분야 세트 마이그레이션(2026-11-19_gap_setNNNN.sql)보다 먼저 적용되게 하려는 것이다
-- (quest_set.unit_id 가 unit(id) 를 참조하고, 비공개 행도 세트보다 먼저 있어야 한다).
-- 여러 번 실행해도 결과가 같다 (단원은 id 가 없을 때만 넣고, 비공개 행은 이미 있으면 건드리지 않는다).
INSERT INTO category_setting (category, is_public) VALUES ('SQL 튜닝', FALSE) ON DUPLICATE KEY UPDATE category = category;
INSERT INTO unit (id, category, title, display_order) SELECT 170, 'SQL 튜닝', '실행계획 읽기', 10 FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM unit WHERE id = 170);
INSERT INTO unit (id, category, title, display_order) SELECT 171, 'SQL 튜닝', '통계와 옵티마이저', 20 FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM unit WHERE id = 171);
INSERT INTO unit (id, category, title, display_order) SELECT 172, 'SQL 튜닝', '인덱스 액세스', 30 FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM unit WHERE id = 172);
INSERT INTO unit (id, category, title, display_order) SELECT 173, 'SQL 튜닝', '조인', 40 FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM unit WHERE id = 173);
INSERT INTO unit (id, category, title, display_order) SELECT 174, 'SQL 튜닝', '서브쿼리와 쿼리 변환', 50 FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM unit WHERE id = 174);
INSERT INTO unit (id, category, title, display_order) SELECT 175, 'SQL 튜닝', '소트·그룹·페이징', 60 FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM unit WHERE id = 175);
INSERT INTO unit (id, category, title, display_order) SELECT 176, 'SQL 튜닝', '파티션과 대용량 처리', 70 FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM unit WHERE id = 176);
INSERT INTO unit (id, category, title, display_order) SELECT 177, 'SQL 튜닝', '락과 동시성', 80 FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM unit WHERE id = 177);
INSERT INTO unit (id, category, title, display_order) SELECT 178, 'SQL 튜닝', '튜닝 종합 사례', 90 FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM unit WHERE id = 178);
