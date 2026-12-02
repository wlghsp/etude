-- 시스템 설계 2회차 세트(830~834)를 단원 안 자리에 끼우고 분야 전체 순서를 다시 매긴다 (2026-12-02). 퀴즈 → 쉬운 실습 → 심화 실습 순.
-- 이름은 2026-12-02_zzz_gap_reorder_network.sql 뒤에 오게 지었다(새 설치에서 옛 재배치가 이 순서를 덮지 않게). 분야의 첫 순서(800)는 그대로다. 다시 실행해도 결과가 같다.
UPDATE quest_set SET display_order = 800 WHERE id = 774;
UPDATE quest_set SET display_order = 801 WHERE id = 775;
UPDATE quest_set SET display_order = 802 WHERE id = 833;
UPDATE quest_set SET display_order = 803 WHERE id = 776;
UPDATE quest_set SET display_order = 804 WHERE id = 777;
UPDATE quest_set SET display_order = 805 WHERE id = 827;
UPDATE quest_set SET display_order = 806 WHERE id = 778;
UPDATE quest_set SET display_order = 807 WHERE id = 779;
UPDATE quest_set SET display_order = 808 WHERE id = 780;
UPDATE quest_set SET display_order = 809 WHERE id = 828;
UPDATE quest_set SET display_order = 810 WHERE id = 781;
UPDATE quest_set SET display_order = 811 WHERE id = 785;
UPDATE quest_set SET display_order = 812 WHERE id = 830;
UPDATE quest_set SET display_order = 813 WHERE id = 829;
UPDATE quest_set SET display_order = 814 WHERE id = 834;
UPDATE quest_set SET display_order = 815 WHERE id = 786;
UPDATE quest_set SET display_order = 816 WHERE id = 831;
UPDATE quest_set SET display_order = 817 WHERE id = 787;
UPDATE quest_set SET display_order = 818 WHERE id = 788;
UPDATE quest_set SET display_order = 819 WHERE id = 789;
UPDATE quest_set SET display_order = 820 WHERE id = 832;
UPDATE quest_set SET display_order = 821 WHERE id = 790;
