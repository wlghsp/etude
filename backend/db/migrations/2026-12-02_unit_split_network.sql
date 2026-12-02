-- 긴 단원 나누기 6차 (네트워크: "네트워크 기초" 21세트 → 4단원), 심화 표시, 591·617 정리. docs/specs/spec_unit_split_round6_network.md
-- 세트 내용·번호·완료 기록은 그대로. 새 단원 행, 네트워크 단원 순서, 심화 표시, 591 의 샌드박스, 617 의 제목만 바꾼다. 여러 번 실행해도 안전하다.
-- 세트의 단원·순서는 뒤에 오는 2026-12-02_zzz_gap_reorder_network.sql 이 절댓값으로 정한다.
INSERT INTO unit (id, category, title, display_order) SELECT 83, '네트워크', '이름 해석과 주소 배정', 6 FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM unit WHERE id = 83);
INSERT INTO unit (id, category, title, display_order) SELECT 84, '네트워크', '웹·TLS·원격 접속', 7 FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM unit WHERE id = 84);
INSERT INTO unit (id, category, title, display_order) SELECT 85, '네트워크', '방화벽·NAT·라우팅 심화', 8 FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM unit WHERE id = 85);
UPDATE unit SET display_order = 9 WHERE id = 68;
UPDATE unit SET display_order = 10 WHERE id = 69;
UPDATE unit SET display_order = 11 WHERE id = 43;
-- 심화: man 페이지 깊이의 퀴즈(dnsmasq, ip route 깊게, 정책 라우팅, TCP sysctl, ip(7)·udp(7)·arp(7)·bridge·ip tunnel)
ALTER TABLE quest_set ADD COLUMN IF NOT EXISTS is_advanced BOOLEAN NOT NULL DEFAULT FALSE;
UPDATE quest_set SET is_advanced = TRUE WHERE id IN (397, 408, 409, 418, 466, 467, 468, 469, 470, 471, 472);
-- 591 은 문제가 모두 퀴즈라 컨테이너를 띄우지 않는 quiz 샌드박스로 (원본 new_sets/set591.py 와 같게)
UPDATE quest_set SET sandbox_type = 'quiz' WHERE id = 591;
-- 장애 상황집 번호: 117 → (2) 575 → (3) 576 → (4) 617 (원본 new_sets/set617.py 와 같게)
UPDATE quest_set SET title = '연결 장애 상황집(4): 중복 IP, 오류 카운터, MTU, 포트 고갈, 지연과 손실' WHERE id = 617;
