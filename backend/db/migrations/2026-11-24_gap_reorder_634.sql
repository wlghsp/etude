-- 빈틈 보강 새 세트(502~541)를 선행 관계에 맞는 자리로 재배치한다 (2026-11-19, scripts/content-gen/reorder_gap_sets.py).
-- 분야별 display_order 를 단원 순서 → 단원 안 순서대로 다시 매기고, 선행 세트가 다른 단원에 있던 상황집 4개의 단원을 옮긴다.
-- 세트 id 는 그대로라 완료 기록은 영향이 없다. 같은 SQL 을 다시 실행해도 결과가 같다.
UPDATE quest_set SET display_order = 580 WHERE id = 634;
UPDATE quest_set SET display_order = 581 WHERE id = 59;
UPDATE quest_set SET display_order = 582 WHERE id = 414;
UPDATE quest_set SET display_order = 583 WHERE id = 415;
UPDATE quest_set SET display_order = 584 WHERE id = 91;
UPDATE quest_set SET display_order = 585 WHERE id = 562;
UPDATE quest_set SET display_order = 586 WHERE id = 514;
UPDATE quest_set SET display_order = 587 WHERE id = 87;
UPDATE quest_set SET display_order = 588 WHERE id = 60;
UPDATE quest_set SET display_order = 589 WHERE id = 99;
UPDATE quest_set SET display_order = 590 WHERE id = 527;
UPDATE quest_set SET display_order = 591 WHERE id = 83;
UPDATE quest_set SET display_order = 592 WHERE id = 102;
UPDATE quest_set SET display_order = 593 WHERE id = 563;
UPDATE quest_set SET display_order = 594 WHERE id = 400;
UPDATE quest_set SET display_order = 595 WHERE id = 564;
UPDATE quest_set SET display_order = 596 WHERE id = 118;
UPDATE quest_set SET display_order = 597 WHERE id = 401;
