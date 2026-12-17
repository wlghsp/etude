-- 새 분야 "서비스 간 통신"(단원 180~185)과 "NoSQL·시계열"(단원 186~195) (docs/specs/spec_comm_nosql_sandbox.md).
-- 분야 설정 행이 없으면 공개로 취급되므로, 세트보다 먼저 비공개 행을 넣는다. 공개는 사용자가 운영에서 category_setting 으로 정한다.
-- 파일 이름을 gap_set000 으로 둔 것은 이 분야 세트 마이그레이션(2026-11-19_gap_setNNNN.sql)보다 먼저 적용되게 하려는 것이다.
-- 여러 번 실행해도 결과가 같다 (단원은 id 가 없을 때만 넣고, 비공개 행은 이미 있으면 건드리지 않는다).
INSERT INTO category_setting (category, is_public) VALUES ('서비스 간 통신', FALSE) ON DUPLICATE KEY UPDATE category = category;
INSERT INTO category_setting (category, is_public) VALUES ('NoSQL·시계열', FALSE) ON DUPLICATE KEY UPDATE category = category;
INSERT INTO unit (id, category, title, display_order) SELECT 180, '서비스 간 통신', 'HTTP/1.1 과 HTTP/2', 10 FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM unit WHERE id = 180);
INSERT INTO unit (id, category, title, display_order) SELECT 181, '서비스 간 통신', 'gRPC', 20 FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM unit WHERE id = 181);
INSERT INTO unit (id, category, title, display_order) SELECT 182, '서비스 간 통신', '실시간 전달: 폴링·롱 폴링·SSE·WebSocket', 30 FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM unit WHERE id = 182);
INSERT INTO unit (id, category, title, display_order) SELECT 183, '서비스 간 통신', '메시지 기반 통신', 40 FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM unit WHERE id = 183);
INSERT INTO unit (id, category, title, display_order) SELECT 184, '서비스 간 통신', '타임아웃·재시도·멱등성', 50 FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM unit WHERE id = 184);
INSERT INTO unit (id, category, title, display_order) SELECT 185, '서비스 간 통신', '통신 방식 고르기', 60 FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM unit WHERE id = 185);
INSERT INTO unit (id, category, title, display_order) SELECT 186, 'NoSQL·시계열', 'NoSQL 고르기', 10 FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM unit WHERE id = 186);
INSERT INTO unit (id, category, title, display_order) SELECT 187, 'NoSQL·시계열', 'MongoDB 문서 모델링과 CRUD', 20 FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM unit WHERE id = 187);
INSERT INTO unit (id, category, title, display_order) SELECT 188, 'NoSQL·시계열', 'MongoDB 인덱스와 explain', 30 FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM unit WHERE id = 188);
INSERT INTO unit (id, category, title, display_order) SELECT 189, 'NoSQL·시계열', 'MongoDB 집계 파이프라인', 40 FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM unit WHERE id = 189);
INSERT INTO unit (id, category, title, display_order) SELECT 190, 'NoSQL·시계열', 'MongoDB 복제셋과 쓰기 보장', 50 FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM unit WHERE id = 190);
INSERT INTO unit (id, category, title, display_order) SELECT 191, 'NoSQL·시계열', 'Redis 자료구조로 모델링', 60 FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM unit WHERE id = 191);
INSERT INTO unit (id, category, title, display_order) SELECT 192, 'NoSQL·시계열', '와이드 컬럼 모델링 (Cassandra)', 70 FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM unit WHERE id = 192);
INSERT INTO unit (id, category, title, display_order) SELECT 193, 'NoSQL·시계열', '시계열 기초와 적재', 80 FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM unit WHERE id = 193);
INSERT INTO unit (id, category, title, display_order) SELECT 194, 'NoSQL·시계열', '연속 집계·다운샘플링·보존·압축', 90 FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM unit WHERE id = 194);
INSERT INTO unit (id, category, title, display_order) SELECT 195, 'NoSQL·시계열', '실시간 데이터 처리', 100 FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM unit WHERE id = 195);
