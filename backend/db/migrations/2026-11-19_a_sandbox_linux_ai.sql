-- AI 실습용 샌드박스 타입 linux-ai (docs/specs/spec_ai_category.md). 여러 번 실행해도 안전하다 (NOT EXISTS 가드).
-- 이름이 2026-11-19_a_ 인 것은 이 타입을 쓰는 세트 마이그레이션(2026-11-19_gap_setNNNN.sql)보다 먼저 돌게 하려는 것이다.
INSERT INTO sandbox (type, image, binds, persistent, description)
SELECT 'linux-ai', 'etude-linux-ai', NULL, FALSE, 'OpenAI 파이썬 SDK·jq 와 실습용 가짜 LLM 서버가 있는 리눅스 환경. 서버는 퀘스트 setup 이 llm-lab-start 로 띄운다(127.0.0.1:8080).'
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM sandbox WHERE type = 'linux-ai');
