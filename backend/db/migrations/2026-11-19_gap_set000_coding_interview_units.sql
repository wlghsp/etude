-- 새 분야 "코딩 인터뷰"의 단원 3개 (docs/specs/spec_coding_interview.md).
-- 분야 설정 행이 없으면 공개로 취급되므로, 세트보다 먼저 비공개 행을 넣는다. 공개는 사용자가 운영에서 category_setting 으로 정한다.
-- 파일 이름을 gap_set000 으로 둔 것은 이 분야 세트 마이그레이션(2026-11-19_gap_set1808~1824.sql)보다 먼저 적용되게 하려는 것이다.
-- 여러 번 실행해도 결과가 같다 (단원은 id 가 없을 때만 넣고, 비공개 행은 이미 있으면 건드리지 않는다).
INSERT INTO category_setting (category, is_public) VALUES ('코딩 인터뷰', FALSE) ON DUPLICATE KEY UPDATE category = category;
INSERT INTO unit (id, category, title, display_order) SELECT 221, '코딩 인터뷰', '푸는 법과 말하는 법', 10 FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM unit WHERE id = 221);
INSERT INTO unit (id, category, title, display_order) SELECT 222, '코딩 인터뷰', '모의 코딩 인터뷰', 20 FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM unit WHERE id = 222);
INSERT INTO unit (id, category, title, display_order) SELECT 223, '코딩 인터뷰', '행동 인터뷰', 30 FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM unit WHERE id = 223);
