-- 시스템 설계 단원 추가 3 의 셋째 묶음 (docs/specs/spec_system_design_category.md "단원 추가 3"). 세트 1977~ 보다 먼저 실행된다. 여러 번 실행해도 결과가 같다.
INSERT INTO unit (id, category, title, display_order) SELECT 253, '시스템 설계', '여러 지역과 재해 복구', 220 FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM unit WHERE id = 253);
INSERT INTO unit (id, category, title, display_order) SELECT 255, '시스템 설계', '서비스 나누기', 170 FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM unit WHERE id = 255);
