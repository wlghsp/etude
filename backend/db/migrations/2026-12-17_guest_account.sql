-- 손님 계정 표시 (docs/specs/spec_guest_account.md).
-- 컬럼 추가만 한다. 기존 계정은 모두 손님이 아님(FALSE)으로 시작한다. 다시 실행해도 결과가 같다.
ALTER TABLE user ADD COLUMN IF NOT EXISTS is_guest BOOLEAN NOT NULL DEFAULT FALSE;
