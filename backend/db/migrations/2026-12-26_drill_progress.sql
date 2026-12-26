-- 계산 훈련의 유형별 기록 (docs/specs/spec_drill.md). 원본: 00_schema.sql
-- 표 추가만 한다. 다시 실행해도 결과가 같다.
CREATE TABLE IF NOT EXISTS drill_progress (
  user_id    INT NOT NULL,
  skill      VARCHAR(40) NOT NULL,
  box        TINYINT NOT NULL DEFAULT 0 COMMENT '단계 0~5. 오를수록 오래 뒤에 다시 나온다',
  due_on     DATE NOT NULL COMMENT '다시 볼 날 (한국 날짜)',
  attempts   INT NOT NULL DEFAULT 0,
  correct    INT NOT NULL DEFAULT 0,
  updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  PRIMARY KEY (user_id, skill)
  -- 외래 키는 두지 않는다 (set_completion 과 같은 이유)
);
