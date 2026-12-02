-- "이대로 쓸게요"를 계정에 저장 (docs/specs/spec_password_nudge_keep.md).
-- 컬럼 추가만 한다. 기존 계정은 NULL 로 시작한다. 다시 실행해도 결과가 같다.
ALTER TABLE user ADD COLUMN IF NOT EXISTS password_nudge_kept_at DATETIME NULL;
