-- 코딩 인터뷰: 어려운 1809·1810·1812 를 쉬운 모의(224) 뒤의 단원 229 로 옮기고, 새 세트 1846 이 1823(이야기 쓰기) 앞에 오게 한다 (docs/specs/spec_coding_interview.md "3차").
-- 절댓값으로 적어 여러 번 실행해도 결과가 같다.
UPDATE quest_set SET unit_id = 229, display_order = 1050 WHERE id = 1809;
UPDATE quest_set SET unit_id = 229, display_order = 1051 WHERE id = 1810;
UPDATE quest_set SET unit_id = 229, display_order = 1052 WHERE id = 1812;
UPDATE quest_set SET display_order = 1027 WHERE id = 1823;
UPDATE quest_set SET display_order = 1028 WHERE id = 1824;
