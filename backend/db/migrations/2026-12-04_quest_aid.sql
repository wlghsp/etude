-- 힌트·풀이 사용을 서버가 기록한다 (docs/specs/spec_anti_cheat.md 1절). 원본: 00_schema.sql
-- 표 추가만 한다. 다시 실행해도 결과가 같다.
CREATE TABLE IF NOT EXISTS quest_aid (
  id           INT AUTO_INCREMENT PRIMARY KEY,
  user_id      INT NOT NULL,
  quest_id     INT NOT NULL,
  quest_set_id INT NOT NULL,
  session_id   VARCHAR(36) NOT NULL,
  kind         ENUM('hint', 'solution') NOT NULL,
  used_at      DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  UNIQUE KEY uq_quest_aid (user_id, quest_id, session_id, kind),
  KEY idx_quest_aid_set (user_id, quest_set_id)
  -- 외래 키는 두지 않는다 (set_completion 과 같은 이유: 환경마다 id 타입이 달라 맞추기 어렵고, 서버가 검증한 뒤에만 쓴다)
);
