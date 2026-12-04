-- OpenStack 첫 실습 세트(1060·1061·1062)를 관련 퀴즈 바로 뒤에 둔다 (2026-12-04, OpenStack 조각 4. docs/specs/spec_openstack_lab.md).
-- 1060 은 356(서버를 만들 때 고르는 것들) 뒤, 1061 은 358(보안 그룹·플로팅 IP) 뒤, 1062 는 362(openstack 명령과 문제 살펴보기) 뒤.
-- 세트 마이그레이션(2026-11-19_gap_set106N.sql) 뒤에 돈다. 분야 전체를 절댓값으로 적어 다시 실행해도 결과가 같다. 분야의 첫 값(701)은 그대로다.
UPDATE quest_set SET display_order = 701 WHERE id = 353;
UPDATE quest_set SET display_order = 702 WHERE id = 354;
UPDATE quest_set SET display_order = 703 WHERE id = 390;
UPDATE quest_set SET display_order = 704 WHERE id = 355;
UPDATE quest_set SET display_order = 705 WHERE id = 356;
UPDATE quest_set SET display_order = 706 WHERE id = 1060;
UPDATE quest_set SET display_order = 707 WHERE id = 384;
UPDATE quest_set SET display_order = 708 WHERE id = 412;
UPDATE quest_set SET display_order = 709 WHERE id = 413;
UPDATE quest_set SET display_order = 710 WHERE id = 585;
UPDATE quest_set SET display_order = 711 WHERE id = 357;
UPDATE quest_set SET display_order = 712 WHERE id = 358;
UPDATE quest_set SET display_order = 713 WHERE id = 1061;
UPDATE quest_set SET display_order = 714 WHERE id = 385;
UPDATE quest_set SET display_order = 715 WHERE id = 620;
UPDATE quest_set SET display_order = 716 WHERE id = 359;
UPDATE quest_set SET display_order = 717 WHERE id = 360;
UPDATE quest_set SET display_order = 718 WHERE id = 386;
UPDATE quest_set SET display_order = 719 WHERE id = 388;
UPDATE quest_set SET display_order = 720 WHERE id = 608;
UPDATE quest_set SET display_order = 721 WHERE id = 618;
UPDATE quest_set SET display_order = 722 WHERE id = 361;
UPDATE quest_set SET display_order = 723 WHERE id = 362;
UPDATE quest_set SET display_order = 724 WHERE id = 1062;
UPDATE quest_set SET display_order = 725 WHERE id = 387;
UPDATE quest_set SET display_order = 726 WHERE id = 389;
UPDATE quest_set SET display_order = 727 WHERE id = 586;
UPDATE quest_set SET display_order = 728 WHERE id = 607;
UPDATE quest_set SET display_order = 729 WHERE id = 363;
UPDATE quest_set SET display_order = 730 WHERE id = 364;
UPDATE quest_set SET display_order = 731 WHERE id = 391;
UPDATE quest_set SET display_order = 732 WHERE id = 392;
UPDATE quest_set SET display_order = 733 WHERE id = 619;
