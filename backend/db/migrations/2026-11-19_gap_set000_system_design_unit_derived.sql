-- 시스템 설계 새 단원 "파생 데이터 맞추기" (docs/specs/spec_system_design_category.md "단원 추가 2 (2026-12-03)" 4번).
-- 단원 94(배치 작업 설계, 79) 다음의 80. 그 자리에 있던 종합 단원 82("작은 설계 종합")는 분야의 맨 끝에 남도록 90 으로 옮긴다(명세의 같은 절).
-- 파일 이름을 gap_set000_ 으로 둔 것은 세트 마이그레이션(2026-11-19_gap_setNNN.sql)보다 먼저 적용되게 하려는 것이다. 여러 번 실행해도 결과가 같다.
UPDATE unit SET display_order = 90 WHERE id = 82;
INSERT INTO unit (id, category, title, display_order) SELECT 95, '시스템 설계', '파생 데이터 맞추기', 80 FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM unit WHERE id = 95);
