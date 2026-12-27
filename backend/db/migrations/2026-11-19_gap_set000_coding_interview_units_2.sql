-- 분야 "코딩 인터뷰"의 단원 5개를 더한다 (docs/specs/spec_coding_interview.md "2차 단원").
-- 파일 이름을 gap_set000 으로 둔 것은 이 단원을 쓰는 세트 마이그레이션(2026-11-19_gap_set1825~1840.sql)보다 먼저 적용되게 하려는 것이다.
-- 여러 번 실행해도 결과가 같다 (id 가 없을 때만 넣는다).
INSERT INTO unit (id, category, title, display_order) SELECT 224, '코딩 인터뷰', '몸풀기 모의 인터뷰', 15 FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM unit WHERE id = 224);
INSERT INTO unit (id, category, title, display_order) SELECT 228, '코딩 인터뷰', '온라인 코딩 테스트', 22 FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM unit WHERE id = 228);
INSERT INTO unit (id, category, title, display_order) SELECT 225, '코딩 인터뷰', '클래스로 설계하기', 24 FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM unit WHERE id = 225);
INSERT INTO unit (id, category, title, display_order) SELECT 226, '코딩 인터뷰', '기술 질문과 꼬리 질문', 26 FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM unit WHERE id = 226);
INSERT INTO unit (id, category, title, display_order) SELECT 227, '코딩 인터뷰', '내 프로젝트를 깊이 물을 때', 28 FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM unit WHERE id = 227);
