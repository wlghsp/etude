-- 시스템 설계 새 단원 "중복 처리 막기" (docs/specs/spec_system_design_category.md "단원 추가 (2026-12-02)" 1번).
-- 단원 7(운영을 위한 설계, 70)과 종합(80) 사이의 71. 이 단원의 첫 세트(860~862)와 같은 묶음으로 넣는다.
-- 파일 이름을 gap_set000_ 으로 둔 것은 세트 마이그레이션(2026-11-19_gap_setNNN.sql)보다 먼저 적용되게 하려는 것이다. 여러 번 실행해도 결과가 같다.
INSERT INTO unit (id, category, title, display_order) SELECT 86, '시스템 설계', '중복 처리 막기', 71 FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM unit WHERE id = 86);
