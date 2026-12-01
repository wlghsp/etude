-- XP 규칙 2판: 완료할 때의 실습 문제 수와 첫 시도에 맞힌 문제 수를 완료 기록에 남긴다. docs/specs/spec_xp_rules_v2.md
-- 새 칸은 비어도 되고(옛 기록은 0 으로 본다), 아래에서 옛 기록을 채운다. 여러 번 실행해도 안전하다.
ALTER TABLE set_completion
  ADD COLUMN IF NOT EXISTS terminal_count INT NULL COMMENT '완료할 때 세트의 실습(터미널) 문제 수' AFTER solution_free_count,
  ADD COLUMN IF NOT EXISTS first_try_count INT NULL COMMENT '첫 시도에 맞힌 문제 수 (detail 의 attempts = 1)' AFTER terminal_count;

-- 옛 기록: 실습 문제 수는 지금 세트 구성으로(완료 때 문제 수를 넘지 않게)
UPDATE set_completion sc
SET sc.terminal_count = LEAST(sc.quest_count, (SELECT COUNT(*) FROM quest q WHERE q.quest_set_id = sc.quest_set_id AND q.kind = 'terminal'))
WHERE sc.terminal_count IS NULL;

-- 옛 기록: 첫 시도 수는 저장된 detail 의 attempts = 1 인 문제 수. 문제별 내역이 없는(이관된) 기록은 0 으로 둔다 (xp-backfill.ts 와 같은 계산)
UPDATE set_completion sc
SET sc.first_try_count = IF(sc.detail IS NOT NULL AND JSON_VALID(sc.detail),
  (SELECT COUNT(*) FROM JSON_TABLE(sc.detail, '$[*]' COLUMNS (attempts INT PATH '$.attempts')) AS d WHERE d.attempts = 1), 0)
WHERE sc.first_try_count IS NULL;
