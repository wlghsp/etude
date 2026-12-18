-- 진짜 RabbitMQ 실습용 샌드박스 타입 linux-rabbitmq (docs/specs/spec_rabbitmq_sandbox.md). 여러 번 실행해도 안전하다 (NOT EXISTS 가드).
-- 이름이 2026-11-19_a_ 인 것은 이 타입을 쓰는 세트 마이그레이션(2026-11-19_gap_setNNNN.sql)보다 먼저 돌게 하려는 것이다.
INSERT INTO sandbox (type, image, binds, persistent, description)
SELECT 'linux-rabbitmq', 'etude-linux-rabbitmq', NULL, FALSE, 'RabbitMQ 3.9(단일 노드, 관리 플러그인)가 설치된 리눅스 환경. 노드는 퀘스트 setup 이 rabbitmq-lab-start 로 띄운다.'
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM sandbox WHERE type = 'linux-rabbitmq');
