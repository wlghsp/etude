-- XP 규칙 3판: 문제 유형·분야·난이도 가중치. docs/specs/spec_xp_rules_v3.md
-- 완료할 때의 객관식 문제 수를 완료 기록에 남기고(옛 기록은 아래에서 채운다), 분야별 XP 배율 표를 만든다. 여러 번 실행해도 안전하다.
ALTER TABLE set_completion
  ADD COLUMN IF NOT EXISTS choice_count INT NULL COMMENT '완료할 때 세트의 객관식 문제 수 (XP 3판)' AFTER first_try_count;

-- 실습 수가 비어 있는 행(배포 중 옛 백엔드가 남긴 기록)을 먼저 채운다 (2판 마이그레이션·xp-backfill.ts 와 같은 식). 두 값이 같은 시점의 세트 구성을 따르게 한다
UPDATE set_completion sc
SET sc.terminal_count = LEAST(sc.quest_count, (SELECT COUNT(*) FROM quest q WHERE q.quest_set_id = sc.quest_set_id AND q.kind = 'terminal'))
WHERE sc.terminal_count IS NULL;

-- 옛 기록: 객관식 수는 지금 세트 구성으로, 실습 뒤 남은 문제 수를 넘지 않게. 실습 수가 비어 있으면 지금 구성으로 추정한다 (xp.ts choiceEstimate 와 같은 식)
UPDATE set_completion sc
SET sc.choice_count = LEAST(sc.quest_count - COALESCE(sc.terminal_count, LEAST(sc.quest_count, (SELECT COUNT(*) FROM quest tq WHERE tq.quest_set_id = sc.quest_set_id AND tq.kind = 'terminal'))), (SELECT COUNT(*) FROM quest cq WHERE cq.quest_set_id = sc.quest_set_id AND cq.kind = 'choice'))
WHERE sc.choice_count IS NULL AND sc.terminal_count IS NOT NULL;

-- 분야별 XP 배율. 표에 없는 분야는 1.0 (xp.ts)
CREATE TABLE IF NOT EXISTS category_xp_weight (
  category  VARCHAR(50) PRIMARY KEY,
  xp_weight DECIMAL(3,2) NOT NULL DEFAULT 1.00
);
INSERT INTO category_xp_weight (category, xp_weight) VALUES
  ('네트워크', 1.30),
  ('k8s', 1.20),
  ('데이터베이스', 1.20),
  ('Git', 0.80)
ON DUPLICATE KEY UPDATE xp_weight = VALUES(xp_weight);
