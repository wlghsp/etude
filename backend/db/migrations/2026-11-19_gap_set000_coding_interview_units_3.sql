-- 분야 "코딩 인터뷰"의 단원 229 (docs/specs/spec_coding_interview.md "3차"). 세트 1845 의 마이그레이션보다 먼저 적용되게 gap_set000 으로 둔다.
-- 여러 번 실행해도 결과가 같다 (id 가 없을 때만 넣는다).
INSERT INTO unit (id, category, title, display_order) SELECT 229, '코딩 인터뷰', '방법 고르기와 돌아보기', 17 FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM unit WHERE id = 229);
