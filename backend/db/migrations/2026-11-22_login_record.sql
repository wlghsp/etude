-- 로그인 기록과 비밀번호 변경 시각 (docs/specs/spec_login_record.md).
-- 테이블·컬럼 추가만 한다. 기존 계정의 password_changed_at 은 NULL 로 시작한다. 다시 실행해도 결과가 같다.
CREATE TABLE IF NOT EXISTS login_event (
  id           BIGINT AUTO_INCREMENT PRIMARY KEY,
  user_id      INT NOT NULL,
  logged_in_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  INDEX idx_login_event_time (logged_in_at),
  INDEX idx_login_event_user (user_id),
  FOREIGN KEY (user_id) REFERENCES user(id)
);

ALTER TABLE user ADD COLUMN IF NOT EXISTS password_changed_at DATETIME NULL;
