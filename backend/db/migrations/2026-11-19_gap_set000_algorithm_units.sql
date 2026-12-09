-- 새 분야 "알고리즘"의 단원 8개 (docs/specs/spec_algorithm_category.md).
-- 분야 설정 행이 없으면 공개로 취급되므로, 세트보다 먼저 비공개 행을 넣는다. 공개는 사용자가 운영에서 category_setting 으로 정한다.
-- 파일 이름을 gap_set000 으로 둔 것은 이 분야 세트 마이그레이션(2026-11-19_gap_setNNN.sql)보다 먼저 적용되게 하려는 것이다
-- (quest_set.unit_id 가 unit(id) 를 참조하고, 비공개 행도 세트보다 먼저 있어야 한다).
-- 여러 번 실행해도 결과가 같다 (단원은 id 가 없을 때만 넣고, 비공개 행은 이미 있으면 건드리지 않는다).
INSERT INTO category_setting (category, is_public) VALUES ('알고리즘', FALSE) ON DUPLICATE KEY UPDATE category = category;
INSERT INTO unit (id, category, title, display_order) SELECT 130, '알고리즘', '복잡도 감각', 10 FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM unit WHERE id = 130);
INSERT INTO unit (id, category, title, display_order) SELECT 131, '알고리즘', '해시와 집합', 20 FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM unit WHERE id = 131);
INSERT INTO unit (id, category, title, display_order) SELECT 132, '알고리즘', '정렬과 Top-K', 30 FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM unit WHERE id = 132);
INSERT INTO unit (id, category, title, display_order) SELECT 133, '알고리즘', '이진 탐색', 40 FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM unit WHERE id = 133);
INSERT INTO unit (id, category, title, display_order) SELECT 134, '알고리즘', '투 포인터와 윈도우', 50 FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM unit WHERE id = 134);
INSERT INTO unit (id, category, title, display_order) SELECT 135, '알고리즘', '스택과 큐', 60 FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM unit WHERE id = 135);
INSERT INTO unit (id, category, title, display_order) SELECT 136, '알고리즘', '그래프', 70 FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM unit WHERE id = 136);
INSERT INTO unit (id, category, title, display_order) SELECT 137, '알고리즘', '구간과 탐욕', 80 FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM unit WHERE id = 137);
