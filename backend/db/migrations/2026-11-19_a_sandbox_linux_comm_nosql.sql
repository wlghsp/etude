-- 서비스 간 통신·NoSQL·시계열 실습용 샌드박스 타입 linux-comm·linux-nosql (docs/specs/spec_comm_nosql_sandbox.md). 여러 번 실행해도 안전하다 (NOT EXISTS 가드).
-- 이름이 2026-11-19_a_ 인 것은 이 타입을 쓰는 세트 마이그레이션(2026-11-19_gap_setNNNN.sql)보다 먼저 돌게 하려는 것이다.
INSERT INTO sandbox (type, image, binds, persistent, description)
SELECT 'linux-comm', 'etude-linux-comm', NULL, FALSE, '서비스 간 통신 실습 환경(HTTP/1.1·HTTP/2·gRPC·SSE·WebSocket 실습 서버와 curl·h2load·grpcurl). 서버는 퀘스트 setup 이 comm-lab-start 로 띄운다.'
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM sandbox WHERE type = 'linux-comm');
INSERT INTO sandbox (type, image, binds, persistent, description)
SELECT 'linux-nosql', 'etude-linux-nosql', NULL, FALSE, 'NoSQL·시계열 실습 환경(PostgreSQL 17 + TimescaleDB, MongoDB 8.0, Redis). 서버는 퀘스트 setup 이 tsdb-lab-start·mongo-lab-start 로 띄운다.'
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM sandbox WHERE type = 'linux-nosql');
