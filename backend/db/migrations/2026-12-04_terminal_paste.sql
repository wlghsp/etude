-- 터미널 붙여넣기 기록 (docs/specs/spec_anti_cheat.md 4절). 원본: 00_schema.sql
-- 표 추가만 한다. 다시 실행해도 결과가 같다. 입력 내용은 저장하지 않고 글자 수만 남긴다.
CREATE TABLE IF NOT EXISTS terminal_paste (
  id           INT AUTO_INCREMENT PRIMARY KEY,
  user_id      INT NOT NULL,
  quest_id     INT NOT NULL,
  quest_set_id INT NOT NULL,
  chars        INT NOT NULL,
  pasted_at    DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  KEY idx_terminal_paste_user (user_id, pasted_at)
);
