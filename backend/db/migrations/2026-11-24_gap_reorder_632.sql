-- 빈틈 보강 새 세트(502~541)를 선행 관계에 맞는 자리로 재배치한다 (2026-11-19, scripts/content-gen/reorder_gap_sets.py).
-- 분야별 display_order 를 단원 순서 → 단원 안 순서대로 다시 매기고, 선행 세트가 다른 단원에 있던 상황집 4개의 단원을 옮긴다.
-- 세트 id 는 그대로라 완료 기록은 영향이 없다. 같은 SQL 을 다시 실행해도 결과가 같다.
UPDATE quest_set SET display_order = 315 WHERE id = 633;
UPDATE quest_set SET display_order = 316 WHERE id = 119;
UPDATE quest_set SET display_order = 317 WHERE id = 120;
UPDATE quest_set SET display_order = 318 WHERE id = 121;
UPDATE quest_set SET display_order = 319 WHERE id = 424;
UPDATE quest_set SET display_order = 320 WHERE id = 511;
UPDATE quest_set SET display_order = 321 WHERE id = 631;
UPDATE quest_set SET display_order = 322 WHERE id = 632;
UPDATE quest_set SET display_order = 323 WHERE id = 14;
