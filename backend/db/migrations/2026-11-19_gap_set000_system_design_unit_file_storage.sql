-- 시스템 설계 새 단원 "파일·이미지 저장과 전송" (docs/specs/spec_system_design_category.md "단원 추가 (2026-12-02)" 3번).
-- 단원 87(트래픽 급증과 요청 한도, 72) 다음의 73. 이 단원의 첫 세트(866~868)와 같은 묶음으로 넣는다.
-- 파일 이름을 gap_set000_ 으로 둔 것은 세트 마이그레이션(2026-11-19_gap_setNNN.sql)보다 먼저 적용되게 하려는 것이다. 여러 번 실행해도 결과가 같다.
INSERT INTO unit (id, category, title, display_order) SELECT 88, '시스템 설계', '파일·이미지 저장과 전송', 73 FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM unit WHERE id = 88);
