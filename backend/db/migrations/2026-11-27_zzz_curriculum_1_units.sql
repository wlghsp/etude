-- 단원 순서 조정 (2026-11-27, 커리큘럼 감사 2, docs/specs/spec_units.md "단원·세트 순서 조정").
-- 리눅스: 입문 단원 2·57 을 그것을 전제하는 51~56 앞으로. Git: rebase 심화(49)를 원격(15)·되돌리기(17)·기록(42) 뒤로.
-- 세트 순서는 이어지는 마이그레이션(2026-11-27_zzz_curriculum_2_sets.sql)이 맞춘다. 여러 번 실행해도 결과가 같다.
UPDATE unit SET display_order = 11 WHERE id = 2;
UPDATE unit SET display_order = 12 WHERE id = 57;
UPDATE unit SET display_order = 13 WHERE id = 51;
UPDATE unit SET display_order = 14 WHERE id = 52;
UPDATE unit SET display_order = 15 WHERE id = 53;
UPDATE unit SET display_order = 16 WHERE id = 54;
UPDATE unit SET display_order = 17 WHERE id = 55;
UPDATE unit SET display_order = 18 WHERE id = 56;
UPDATE unit SET display_order = 47 WHERE id = 49;
