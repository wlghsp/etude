-- 코딩 인터뷰: 새 세트 1848(테스트 쓰기)이 1840 뒤에, 2000(경력이 쌓이면 받는 질문)이 1846 과 1823(이야기 쓰기) 사이에 오게 한다 (docs/specs/spec_coding_interview.md "4차").
-- 절댓값으로 적어 여러 번 실행해도 결과가 같다.
UPDATE quest_set SET display_order = 1005 WHERE id = 1840;
UPDATE quest_set SET display_order = 1028 WHERE id = 1823;
UPDATE quest_set SET display_order = 1029 WHERE id = 1824;
