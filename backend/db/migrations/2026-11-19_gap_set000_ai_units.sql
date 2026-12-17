-- 새 분야 "AI"의 단원 10개 (docs/specs/spec_ai_category.md).
-- 분야 설정 행이 없으면 공개로 취급되므로, 세트보다 먼저 비공개 행을 넣는다. 공개는 사용자가 운영에서 category_setting 으로 정한다.
-- 파일 이름을 gap_set000 으로 둔 것은 이 분야 세트 마이그레이션(2026-11-19_gap_setNNNN.sql)보다 먼저 적용되게 하려는 것이다.
-- 여러 번 실행해도 결과가 같다 (단원은 id 가 없을 때만 넣고, 비공개 행은 이미 있으면 건드리지 않는다).
INSERT INTO category_setting (category, is_public) VALUES ('AI', FALSE) ON DUPLICATE KEY UPDATE category = category;
INSERT INTO unit (id, category, title, display_order) SELECT 160, 'AI', 'LLM API 기초', 10 FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM unit WHERE id = 160);
INSERT INTO unit (id, category, title, display_order) SELECT 161, 'AI', '프롬프트와 구조화 출력', 20 FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM unit WHERE id = 161);
INSERT INTO unit (id, category, title, display_order) SELECT 162, 'AI', '함수 호출', 30 FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM unit WHERE id = 162);
INSERT INTO unit (id, category, title, display_order) SELECT 163, 'AI', '임베딩과 벡터 검색', 40 FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM unit WHERE id = 163);
INSERT INTO unit (id, category, title, display_order) SELECT 164, 'AI', 'RAG 만들기', 50 FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM unit WHERE id = 164);
INSERT INTO unit (id, category, title, display_order) SELECT 165, 'AI', '에이전트 만들기', 60 FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM unit WHERE id = 165);
INSERT INTO unit (id, category, title, display_order) SELECT 166, 'AI', 'MCP 와 도구 권한', 70 FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM unit WHERE id = 166);
INSERT INTO unit (id, category, title, display_order) SELECT 167, 'AI', '지식 그래프 만들기', 80 FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM unit WHERE id = 167);
INSERT INTO unit (id, category, title, display_order) SELECT 168, 'AI', 'GraphRAG', 90 FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM unit WHERE id = 168);
INSERT INTO unit (id, category, title, display_order) SELECT 169, 'AI', '성능 테스트와 평가', 100 FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM unit WHERE id = 169);
