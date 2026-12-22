-- 알고리즘 분야의 2차 단원 21개 (docs/specs/spec_algorithm_category.md "2차 단원"). 분야 비공개 행은 2026-11-19_gap_set000_algorithm_units.sql 이 이미 넣었다.
-- 파일 이름을 gap_set000 으로 둔 것은 이 단원들의 세트 마이그레이션(2026-11-19_gap_set1316~1336, 1750~1770)보다 먼저 적용되게 하려는 것이다 (quest_set.unit_id 가 unit(id) 를 참조한다).
-- display_order 는 1차 단원(130~137 = 10~80) 사이사이에 배우는 순서대로 끼워 넣은 값이다. 여러 번 실행해도 결과가 같다.
INSERT INTO unit (id, category, title, display_order) SELECT 200, '알고리즘', '배열·연결 리스트·해시 테이블의 속', 15 FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM unit WHERE id = 200);
INSERT INTO unit (id, category, title, display_order) SELECT 201, '알고리즘', '정렬 알고리즘과 힙의 원리', 28 FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM unit WHERE id = 201);
INSERT INTO unit (id, category, title, display_order) SELECT 202, '알고리즘', '누적 합·차분 배열·스위프 라인', 55 FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM unit WHERE id = 202);
INSERT INTO unit (id, category, title, display_order) SELECT 203, '알고리즘', '비트 연산과 비트마스크', 65 FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM unit WHERE id = 203);
INSERT INTO unit (id, category, title, display_order) SELECT 204, '알고리즘', '재귀와 분할 정복', 66 FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM unit WHERE id = 204);
INSERT INTO unit (id, category, title, display_order) SELECT 205, '알고리즘', '완전 탐색과 백트래킹', 67 FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM unit WHERE id = 205);
INSERT INTO unit (id, category, title, display_order) SELECT 206, '알고리즘', '트리와 이진 탐색 트리', 68 FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM unit WHERE id = 206);
INSERT INTO unit (id, category, title, display_order) SELECT 207, '알고리즘', '유니온 파인드와 최소 신장 트리', 72 FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM unit WHERE id = 207);
INSERT INTO unit (id, category, title, display_order) SELECT 208, '알고리즘', '최단 경로', 74 FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM unit WHERE id = 208);
INSERT INTO unit (id, category, title, display_order) SELECT 209, '알고리즘', '고급 그래프', 76 FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM unit WHERE id = 209);
INSERT INTO unit (id, category, title, display_order) SELECT 210, '알고리즘', '동적 계획법 기초', 90 FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM unit WHERE id = 210);
INSERT INTO unit (id, category, title, display_order) SELECT 211, '알고리즘', '동적 계획법 심화', 100 FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM unit WHERE id = 211);
INSERT INTO unit (id, category, title, display_order) SELECT 212, '알고리즘', '트라이', 110 FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM unit WHERE id = 212);
INSERT INTO unit (id, category, title, display_order) SELECT 213, '알고리즘', '문자열 검색', 120 FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM unit WHERE id = 213);
INSERT INTO unit (id, category, title, display_order) SELECT 214, '알고리즘', '펜윅 트리', 130 FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM unit WHERE id = 214);
INSERT INTO unit (id, category, title, display_order) SELECT 215, '알고리즘', '세그먼트 트리', 140 FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM unit WHERE id = 215);
INSERT INTO unit (id, category, title, display_order) SELECT 216, '알고리즘', '희소 표·최소 공통 조상·제곱근 분할', 150 FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM unit WHERE id = 216);
INSERT INTO unit (id, category, title, display_order) SELECT 217, '알고리즘', '수학과 정수론', 160 FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM unit WHERE id = 217);
INSERT INTO unit (id, category, title, display_order) SELECT 218, '알고리즘', '확률적 자료구조와 무작위', 170 FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM unit WHERE id = 218);
INSERT INTO unit (id, category, title, display_order) SELECT 219, '알고리즘', '기하와 게임', 180 FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM unit WHERE id = 219);
INSERT INTO unit (id, category, title, display_order) SELECT 220, '알고리즘', '어려운 문제와 알고리즘 설계', 190 FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM unit WHERE id = 220);
