-- 시간 제한 세트를 마감 전에 스스로 마친 시각 (docs/specs/spec_coding_interview.md). 여러 번 실행해도 결과가 같다.
ALTER TABLE set_run ADD COLUMN IF NOT EXISTS finished_at DATETIME NULL;
