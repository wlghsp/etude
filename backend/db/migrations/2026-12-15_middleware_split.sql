-- 미들웨어 분야를 주제별 분야 5개로 나눈다 (docs/specs/spec_middleware_split.md). 세트·문제 내용은 바꾸지 않는다.
-- 여러 번 실행해도 결과가 같다: 설정·접근 행은 INSERT IGNORE, 단원은 없을 때만 넣고, 세트는 절댓값으로 바꾸고, 옛 단원은 세트가 없을 때만 지운다.
-- 점검: scripts/check-middleware-split.sh

-- 1. 새 분야의 공개 설정을 세트보다 먼저 넣는다. 미들웨어 행의 값을 따르고, 행이 없으면 비공개(행이 없는 분야는 공개로 취급되므로).
INSERT IGNORE INTO category_setting (category, is_public) SELECT '로드밸런서', COALESCE((SELECT is_public FROM category_setting WHERE category = '미들웨어'), FALSE) FROM DUAL;
INSERT IGNORE INTO category_setting (category, is_public) SELECT '관측', COALESCE((SELECT is_public FROM category_setting WHERE category = '미들웨어'), FALSE) FROM DUAL;
INSERT IGNORE INTO category_setting (category, is_public) SELECT '메시지 큐', COALESCE((SELECT is_public FROM category_setting WHERE category = '미들웨어'), FALSE) FROM DUAL;
INSERT IGNORE INTO category_setting (category, is_public) SELECT 'Elasticsearch', COALESCE((SELECT is_public FROM category_setting WHERE category = '미들웨어'), FALSE) FROM DUAL;
INSERT IGNORE INTO category_setting (category, is_public) SELECT '배포 파이프라인', COALESCE((SELECT is_public FROM category_setting WHERE category = '미들웨어'), FALSE) FROM DUAL;

-- 2. 미들웨어 분야 접근을 허용받은 사용자를 새 분야에도 허용한다.
INSERT IGNORE INTO category_access (category, user_id) SELECT '로드밸런서', user_id FROM category_access WHERE category = '미들웨어';
INSERT IGNORE INTO category_access (category, user_id) SELECT '관측', user_id FROM category_access WHERE category = '미들웨어';
INSERT IGNORE INTO category_access (category, user_id) SELECT '메시지 큐', user_id FROM category_access WHERE category = '미들웨어';
INSERT IGNORE INTO category_access (category, user_id) SELECT 'Elasticsearch', user_id FROM category_access WHERE category = '미들웨어';
INSERT IGNORE INTO category_access (category, user_id) SELECT '배포 파이프라인', user_id FROM category_access WHERE category = '미들웨어';

-- 3. 단원 (기초 → 운영 → 장애 대응).
INSERT INTO unit (id, category, title, display_order) SELECT 140, '로드밸런서', 'HAProxy 기초', 10 FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM unit WHERE id = 140);
INSERT INTO unit (id, category, title, display_order) SELECT 141, '로드밸런서', 'HAProxy 운영', 20 FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM unit WHERE id = 141);
INSERT INTO unit (id, category, title, display_order) SELECT 142, '로드밸런서', 'Nginx 와 서비스 메시', 30 FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM unit WHERE id = 142);
INSERT INTO unit (id, category, title, display_order) SELECT 143, '로드밸런서', '장애 대응', 40 FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM unit WHERE id = 143);
INSERT INTO unit (id, category, title, display_order) SELECT 144, '관측', '관측 기초', 10 FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM unit WHERE id = 144);
INSERT INTO unit (id, category, title, display_order) SELECT 145, '관측', 'Prometheus 운영', 20 FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM unit WHERE id = 145);
INSERT INTO unit (id, category, title, display_order) SELECT 146, '관측', '장애 대응', 30 FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM unit WHERE id = 146);
INSERT INTO unit (id, category, title, display_order) SELECT 147, '메시지 큐', '메시지 큐 기초', 10 FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM unit WHERE id = 147);
INSERT INTO unit (id, category, title, display_order) SELECT 148, '메시지 큐', 'Kafka 운영', 20 FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM unit WHERE id = 148);
INSERT INTO unit (id, category, title, display_order) SELECT 149, '메시지 큐', 'RabbitMQ 와 Redis 큐 운영', 30 FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM unit WHERE id = 149);
INSERT INTO unit (id, category, title, display_order) SELECT 150, '메시지 큐', 'CDC 와 아웃박스', 40 FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM unit WHERE id = 150);
INSERT INTO unit (id, category, title, display_order) SELECT 151, '메시지 큐', '장애 대응', 50 FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM unit WHERE id = 151);
INSERT INTO unit (id, category, title, display_order) SELECT 152, 'Elasticsearch', 'Elasticsearch 기초', 10 FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM unit WHERE id = 152);
INSERT INTO unit (id, category, title, display_order) SELECT 153, 'Elasticsearch', 'Elasticsearch 운영', 20 FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM unit WHERE id = 153);
INSERT INTO unit (id, category, title, display_order) SELECT 154, 'Elasticsearch', '장애 대응', 30 FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM unit WHERE id = 154);
INSERT INTO unit (id, category, title, display_order) SELECT 155, '배포 파이프라인', 'CI/CD 기초', 10 FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM unit WHERE id = 155);
INSERT INTO unit (id, category, title, display_order) SELECT 156, '배포 파이프라인', '레지스트리 운영', 20 FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM unit WHERE id = 156);
INSERT INTO unit (id, category, title, display_order) SELECT 157, '배포 파이프라인', '시크릿 관리', 30 FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM unit WHERE id = 157);
INSERT INTO unit (id, category, title, display_order) SELECT 158, '배포 파이프라인', '장애 대응', 40 FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM unit WHERE id = 158);

-- 4. 세트를 옮긴다. 순서는 단원 안에서 표 순서대로 다시 매긴다.
UPDATE quest_set SET category = '로드밸런서', unit_id = 140, display_order = 90 WHERE id = 51;
UPDATE quest_set SET category = '로드밸런서', unit_id = 140, display_order = 91 WHERE id = 63;
UPDATE quest_set SET category = '로드밸런서', unit_id = 141, display_order = 92 WHERE id = 72;
UPDATE quest_set SET category = '로드밸런서', unit_id = 141, display_order = 93 WHERE id = 84;
UPDATE quest_set SET category = '로드밸런서', unit_id = 141, display_order = 94 WHERE id = 1023;
UPDATE quest_set SET category = '로드밸런서', unit_id = 141, display_order = 95 WHERE id = 1025;
UPDATE quest_set SET category = '로드밸런서', unit_id = 142, display_order = 96 WHERE id = 766;
UPDATE quest_set SET category = '로드밸런서', unit_id = 142, display_order = 97 WHERE id = 70;
UPDATE quest_set SET category = '로드밸런서', unit_id = 142, display_order = 98 WHERE id = 92;
UPDATE quest_set SET category = '로드밸런서', unit_id = 143, display_order = 99 WHERE id = 98;
UPDATE quest_set SET category = '관측', unit_id = 144, display_order = 100 WHERE id = 57;
UPDATE quest_set SET category = '관측', unit_id = 145, display_order = 101 WHERE id = 90;
UPDATE quest_set SET category = '관측', unit_id = 145, display_order = 102 WHERE id = 103;
UPDATE quest_set SET category = '관측', unit_id = 145, display_order = 103 WHERE id = 1052;
UPDATE quest_set SET category = '관측', unit_id = 145, display_order = 104 WHERE id = 74;
UPDATE quest_set SET category = '관측', unit_id = 145, display_order = 105 WHERE id = 88;
UPDATE quest_set SET category = '관측', unit_id = 146, display_order = 106 WHERE id = 104;
UPDATE quest_set SET category = '메시지 큐', unit_id = 147, display_order = 107 WHERE id = 58;
UPDATE quest_set SET category = '메시지 큐', unit_id = 147, display_order = 108 WHERE id = 66;
UPDATE quest_set SET category = '메시지 큐', unit_id = 147, display_order = 109 WHERE id = 101;
UPDATE quest_set SET category = '메시지 큐', unit_id = 147, display_order = 110 WHERE id = 86;
UPDATE quest_set SET category = '메시지 큐', unit_id = 148, display_order = 111 WHERE id = 67;
UPDATE quest_set SET category = '메시지 큐', unit_id = 148, display_order = 112 WHERE id = 89;
UPDATE quest_set SET category = '메시지 큐', unit_id = 148, display_order = 113 WHERE id = 1015;
UPDATE quest_set SET category = '메시지 큐', unit_id = 149, display_order = 114 WHERE id = 1012;
UPDATE quest_set SET category = '메시지 큐', unit_id = 149, display_order = 115 WHERE id = 1040;
UPDATE quest_set SET category = '메시지 큐', unit_id = 149, display_order = 116 WHERE id = 1053;
UPDATE quest_set SET category = '메시지 큐', unit_id = 150, display_order = 117 WHERE id = 68;
UPDATE quest_set SET category = '메시지 큐', unit_id = 150, display_order = 118 WHERE id = 1110;
UPDATE quest_set SET category = '메시지 큐', unit_id = 150, display_order = 119 WHERE id = 1123;
UPDATE quest_set SET category = '메시지 큐', unit_id = 151, display_order = 120 WHERE id = 114;
UPDATE quest_set SET category = '메시지 큐', unit_id = 151, display_order = 121 WHERE id = 69;
UPDATE quest_set SET category = '메시지 큐', unit_id = 151, display_order = 122 WHERE id = 73;
UPDATE quest_set SET category = '메시지 큐', unit_id = 151, display_order = 123 WHERE id = 1007;
UPDATE quest_set SET category = 'Elasticsearch', unit_id = 152, display_order = 124 WHERE id = 62;
UPDATE quest_set SET category = 'Elasticsearch', unit_id = 152, display_order = 125 WHERE id = 112;
UPDATE quest_set SET category = 'Elasticsearch', unit_id = 153, display_order = 126 WHERE id = 71;
UPDATE quest_set SET category = 'Elasticsearch', unit_id = 153, display_order = 127 WHERE id = 1019;
UPDATE quest_set SET category = 'Elasticsearch', unit_id = 153, display_order = 128 WHERE id = 76;
UPDATE quest_set SET category = 'Elasticsearch', unit_id = 153, display_order = 129 WHERE id = 1115;
UPDATE quest_set SET category = 'Elasticsearch', unit_id = 154, display_order = 130 WHERE id = 113;
UPDATE quest_set SET category = '배포 파이프라인', unit_id = 155, display_order = 131 WHERE id = 64;
UPDATE quest_set SET category = '배포 파이프라인', unit_id = 155, display_order = 132 WHERE id = 82;
UPDATE quest_set SET category = '배포 파이프라인', unit_id = 155, display_order = 133 WHERE id = 93;
UPDATE quest_set SET category = '배포 파이프라인', unit_id = 156, display_order = 134 WHERE id = 1041;
UPDATE quest_set SET category = '배포 파이프라인', unit_id = 156, display_order = 135 WHERE id = 1109;
UPDATE quest_set SET category = '배포 파이프라인', unit_id = 156, display_order = 136 WHERE id = 1125;
UPDATE quest_set SET category = '배포 파이프라인', unit_id = 157, display_order = 137 WHERE id = 110;
UPDATE quest_set SET category = '배포 파이프라인', unit_id = 157, display_order = 138 WHERE id = 111;
UPDATE quest_set SET category = '배포 파이프라인', unit_id = 157, display_order = 139 WHERE id = 1008;
UPDATE quest_set SET category = '배포 파이프라인', unit_id = 157, display_order = 140 WHERE id = 1050;
UPDATE quest_set SET category = '배포 파이프라인', unit_id = 158, display_order = 141 WHERE id = 116;
-- Redis 세트는 같은 주제가 있는 데이터베이스 단원 31(Redis) 끝으로. 데이터베이스는 공개 분야라 세트 단위로 비공개로 둔다.
UPDATE quest_set SET category = '데이터베이스', unit_id = 31, display_order = 193, is_public = FALSE WHERE id = 767 AND category = '미들웨어';
UPDATE quest_set SET category = '데이터베이스', unit_id = 31, display_order = 194, is_public = FALSE WHERE id = 1051 AND category = '미들웨어';
UPDATE quest_set SET category = '데이터베이스', unit_id = 31, display_order = 195, is_public = FALSE WHERE id = 1054 AND category = '미들웨어';
-- 동시성 세트(flock·pid 락·재시도·멱등)는 시스템 설계 단원 86(중복 처리 막기) 끝으로. 시스템 설계는 비공개 분야다.
UPDATE quest_set SET category = '시스템 설계', unit_id = 86, display_order = 839 WHERE id = 100;
UPDATE quest_set SET category = '시스템 설계', unit_id = 86, display_order = 840 WHERE id = 115;

-- 5. 세트가 남지 않은 옛 미들웨어 단원을 지운다.
DELETE FROM unit WHERE category = '미들웨어' AND id IN (13, 18, 19, 22, 23, 24, 25, 27, 28) AND NOT EXISTS (SELECT 1 FROM quest_set s WHERE s.unit_id = unit.id);
