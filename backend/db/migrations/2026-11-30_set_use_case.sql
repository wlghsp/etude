-- 세트마다 "이걸 배우면" 한 줄을 담는 열 (docs/specs/spec_set_use_case.md). 문구는 2026-11-30_set_use_case_text.sql 이 채운다.
ALTER TABLE quest_set ADD COLUMN IF NOT EXISTS use_case VARCHAR(255) NULL;
