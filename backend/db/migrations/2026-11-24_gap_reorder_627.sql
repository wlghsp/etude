-- 빈틈 보강 새 세트(502~541)를 선행 관계에 맞는 자리로 재배치한다 (2026-11-19, scripts/content-gen/reorder_gap_sets.py).
-- 분야별 display_order 를 단원 순서 → 단원 안 순서대로 다시 매기고, 선행 세트가 다른 단원에 있던 상황집 4개의 단원을 옮긴다.
-- 세트 id 는 그대로라 완료 기록은 영향이 없다. 같은 SQL 을 다시 실행해도 결과가 같다.
UPDATE quest_set SET display_order = 430 WHERE id = 627;
UPDATE quest_set SET display_order = 431 WHERE id = 54;
UPDATE quest_set SET display_order = 432 WHERE id = 94;
UPDATE quest_set SET display_order = 433 WHERE id = 504;
UPDATE quest_set SET display_order = 434 WHERE id = 495;
UPDATE quest_set SET display_order = 435 WHERE id = 625;
UPDATE quest_set SET display_order = 436 WHERE id = 628;
UPDATE quest_set SET display_order = 437 WHERE id = 56;
UPDATE quest_set SET display_order = 438 WHERE id = 95;
UPDATE quest_set SET display_order = 439 WHERE id = 626;
UPDATE quest_set SET display_order = 440 WHERE id = 365;
UPDATE quest_set SET display_order = 441 WHERE id = 168;
UPDATE quest_set SET display_order = 442 WHERE id = 320;
UPDATE quest_set SET display_order = 443 WHERE id = 180;
UPDATE quest_set SET display_order = 444 WHERE id = 323;
UPDATE quest_set SET display_order = 445 WHERE id = 188;
UPDATE quest_set SET display_order = 446 WHERE id = 325;
UPDATE quest_set SET display_order = 447 WHERE id = 192;
UPDATE quest_set SET display_order = 448 WHERE id = 326;
UPDATE quest_set SET display_order = 449 WHERE id = 196;
UPDATE quest_set SET display_order = 450 WHERE id = 327;
UPDATE quest_set SET display_order = 451 WHERE id = 486;
UPDATE quest_set SET display_order = 452 WHERE id = 491;
