-- 시스템 설계 새 단원 "실시간 연결" (docs/specs/spec_system_design_category.md "단원 추가 2 (2026-12-03)" 6번).
-- 단원 96(장애 감지와 주 서버 전환, 81) 다음의 82. 종합 단원 82 는 _derived 마이그레이션에서 90 으로 옮겨 분야 끝에 있다.
-- 파일 이름을 gap_set000_ 으로 둔 것은 세트 마이그레이션(2026-11-19_gap_setNNN.sql)보다 먼저 적용되게 하려는 것이다. 여러 번 실행해도 결과가 같다.
INSERT INTO unit (id, category, title, display_order) SELECT 97, '시스템 설계', '실시간 연결', 82 FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM unit WHERE id = 97);
