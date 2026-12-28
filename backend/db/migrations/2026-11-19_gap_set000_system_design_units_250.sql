-- 시스템 설계 단원 추가 3 (docs/specs/spec_system_design_category.md "단원 추가 3"). 세트 1950~ 보다 먼저 실행된다. 여러 번 실행해도 결과가 같다.
INSERT INTO unit (id, category, title, display_order) SELECT 250, '시스템 설계', '응답 시간과 부하', 70 FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM unit WHERE id = 250);
INSERT INTO unit (id, category, title, display_order) SELECT 256, '시스템 설계', '처음부터 끝까지 설계하기', 91 FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM unit WHERE id = 256);
