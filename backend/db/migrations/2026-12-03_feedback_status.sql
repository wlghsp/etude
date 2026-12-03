-- 피드백 처리 상태 (docs/specs/spec_admin_feedback.md). 원본: 00_schema.sql
-- 컬럼 추가만 한다. 기존 피드백은 'new' 로 시작한다. 다시 실행해도 결과가 같다.
ALTER TABLE feedback ADD COLUMN IF NOT EXISTS status VARCHAR(10) NOT NULL DEFAULT 'new' COMMENT '처리 상태 new/checked/fixing/done (docs/specs/spec_admin_feedback.md)';
ALTER TABLE feedback ADD COLUMN IF NOT EXISTS status_changed_at DATETIME NULL COMMENT '상태를 마지막으로 바꾼 시각';
