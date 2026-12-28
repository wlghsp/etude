-- 시스템 설계 단원 추가 3 의 둘째 묶음 (docs/specs/spec_system_design_category.md "단원 추가 3"). 세트 1966~ 보다 먼저 실행된다. 여러 번 실행해도 결과가 같다.
INSERT INTO unit (id, category, title, display_order) SELECT 251, '시스템 설계', '저장소 고르기', 60 FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM unit WHERE id = 251);
INSERT INTO unit (id, category, title, display_order) SELECT 252, '시스템 설계', '일관성과 정족수', 210 FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM unit WHERE id = 252);
INSERT INTO unit (id, category, title, display_order) SELECT 254, '시스템 설계', '흐르는 데이터 집계', 200 FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM unit WHERE id = 254);
