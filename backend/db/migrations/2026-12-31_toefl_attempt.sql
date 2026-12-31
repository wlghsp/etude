-- 토플 연습 기록 (docs/specs/spec_toefl.md). 원본: 00_schema.sql
-- 표 추가만 한다. 다시 실행해도 결과가 같다.
CREATE TABLE IF NOT EXISTS toefl_attempt (
  id         INT AUTO_INCREMENT PRIMARY KEY,
  user_id    INT NOT NULL,
  item       VARCHAR(40) NOT NULL COMMENT '문제 key (backend/src/services/toefl)',
  correct    SMALLINT NOT NULL,
  total      SMALLINT NOT NULL,
  answer     TEXT NULL COMMENT '이메일·토론에 쓴 글',
  created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  KEY idx_user_item (user_id, item, id)
  -- 외래 키는 두지 않는다 (drill_progress 와 같은 이유)
);
