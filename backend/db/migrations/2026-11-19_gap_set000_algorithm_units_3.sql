-- 알고리즘 분야의 단원 240~242 (docs/specs/spec_algorithm_category.md "5차"). 세트 1900~1914 의 마이그레이션보다 먼저 적용되게 gap_set000 으로 둔다.
-- 여러 번 실행해도 결과가 같다 (id 가 없을 때만 넣는다).
INSERT INTO unit (id, category, title, display_order) SELECT 240, '알고리즘', '복잡도 판단 1: 몇 번 도는지 세기', 17 FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM unit WHERE id = 240);
INSERT INTO unit (id, category, title, display_order) SELECT 242, '알고리즘', '복잡도 판단 2: 제약 보고 고르기', 105 FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM unit WHERE id = 242);
INSERT INTO unit (id, category, title, display_order) SELECT 241, '알고리즘', '섞어 풀기: 방법을 스스로 고르기', 200 FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM unit WHERE id = 241);
