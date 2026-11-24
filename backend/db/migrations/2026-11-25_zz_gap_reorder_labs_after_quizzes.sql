-- 빈틈 보강 새 세트(502~541)를 선행 관계에 맞는 자리로 재배치한다 (2026-11-19, scripts/content-gen/reorder_gap_sets.py).
-- 분야별 display_order 를 단원 순서 → 단원 안 순서대로 다시 매기고, 선행 세트가 다른 단원에 있던 상황집 4개의 단원을 옮긴다.
-- 세트 id 는 그대로라 완료 기록은 영향이 없다. 같은 SQL 을 다시 실행해도 결과가 같다.
UPDATE quest_set SET display_order = 41 WHERE id = 662;
UPDATE quest_set SET display_order = 42 WHERE id = 679;
UPDATE quest_set SET display_order = 51 WHERE id = 177;
UPDATE quest_set SET display_order = 52 WHERE id = 273;
UPDATE quest_set SET display_order = 53 WHERE id = 642;
UPDATE quest_set SET display_order = 54 WHERE id = 652;
UPDATE quest_set SET display_order = 55 WHERE id = 668;
UPDATE quest_set SET display_order = 56 WHERE id = 680;
UPDATE quest_set SET display_order = 245 WHERE id = 497;
UPDATE quest_set SET display_order = 246 WHERE id = 646;
UPDATE quest_set SET display_order = 273 WHERE id = 482;
UPDATE quest_set SET display_order = 274 WHERE id = 494;
UPDATE quest_set SET display_order = 275 WHERE id = 647;
UPDATE quest_set SET display_order = 276 WHERE id = 667;
UPDATE quest_set SET display_order = 277 WHERE id = 683;
UPDATE quest_set SET display_order = 558 WHERE id = 561;
UPDATE quest_set SET display_order = 559 WHERE id = 687;
