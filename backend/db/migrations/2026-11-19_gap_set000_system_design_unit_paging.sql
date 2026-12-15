-- 시스템 설계 새 단원 "목록 나눠 보기와 ID" (docs/specs/spec_system_design_category.md "단원 추가 2 (2026-12-03)" 7번).
-- 순서 83 은 임시 값이다. 단원 순서는 조율자가 따로 쓰는 순서 마이그레이션이 정한다.
-- 파일 이름을 gap_set000_ 으로 둔 것은 세트 마이그레이션(2026-11-19_gap_setNNN.sql)보다 먼저 적용되게 하려는 것이다. 여러 번 실행해도 결과가 같다.
INSERT INTO unit (id, category, title, display_order) SELECT 98, '시스템 설계', '목록 나눠 보기와 ID', 83 FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM unit WHERE id = 98);
