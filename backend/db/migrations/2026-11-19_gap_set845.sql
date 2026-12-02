-- 세트 845. 여러 번 실행해도 안전하다 (NOT EXISTS 가드). 원본: scripts/content-gen 의 세트 정의(502~504 는 gen_pilot_sets.py, 그 밖은 new_sets/set845.py). 새 설치는 02_content_snapshot.sql. docs/specs/spec_pilot_gap_sets.md
INSERT INTO quest_set (id, title, description, sandbox_type, category)
SELECT 845, '네트워크 큰 그림: 계층 모델, 계층별 주소, 캡슐화, 장비가 보는 층', '네트워크를 처음 배울 때 필요한 큰 그림입니다. TCP/IP 4계층과 OSI 7계층의 대응, 층마다 쓰는 주소(MAC·IP·포트), 데이터가 내려가며 머리말을 붙이는 캡슐화와 이름(프레임·패킷·세그먼트), 스위치·라우터·부하 분산기가 어느 층을 보는지, 유니캐스트·브로드캐스트·멀티캐스트를 문제로 풀어 봅니다.', 'quiz', '네트워크'
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest_set WHERE id = 845);
UPDATE quest_set SET display_order = 90, unit_id = (SELECT id FROM unit WHERE id = 47), icon = '🧅' WHERE id = 845;
ALTER TABLE quest_set ADD COLUMN IF NOT EXISTS use_case VARCHAR(255) NULL;
UPDATE quest_set SET use_case = '장애 신고를 받았을 때 "이름·포트·주소·선 중 어느 층 문제인가" 부터 나눠 생각하는 틀이 돼요.' WHERE id = 845;

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 845, 1, 'TCP/IP 4계층', 'TCP/IP 모델의 4계층을 아래(선에 가까운 쪽)에서 위로 바르게 적은 것은?', '선과 프레임 → 주소와 경로 → 포트와 연결 → 프로그램이 주고받는 내용 순입니다.', NULL, NULL, '[]', 'choice', '["인터넷 → 네트워크 접근 → 응용 → 전송", "네트워크 접근 → 인터넷 → 전송 → 응용", "전송 → 인터넷 → 네트워크 접근 → 응용", "응용 → 전송 → 인터넷 → 네트워크 접근"]', 1, '맨 아래 네트워크 접근(링크) 계층이 이더넷 프레임과 MAC 주소를, 인터넷 계층이 IP 주소와 경로를, 전송 계층이 TCP·UDP 와 포트를, 응용 계층이 HTTP·DNS·SSH 같은 프로그램의 말을 맡습니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 845 AND order_index = 1);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 845, 2, 'OSI 몇 계층에 해당할까', '흔히 "L4 부하 분산기", "L7 부하 분산기" 라고 부릅니다. OSI 7계층으로 L4 와 L7 은 무엇을 보는 층일까요?', 'L3 가 IP 라면 그 바로 위가 L4 입니다.', NULL, NULL, '[]', 'choice', '["L4 는 전송(TCP·UDP 포트), L7 은 응용(HTTP 경로·헤더)", "L4 는 IP 주소, L7 은 MAC 주소", "L4 는 물리 케이블, L7 은 TLS 인증서", "L4 는 응용, L7 은 전송"]', 0, 'OSI 의 L1 물리, L2 데이터 링크(MAC), L3 네트워크(IP), L4 전송(TCP·UDP), L7 응용(HTTP 등)입니다. TCP/IP 4계층의 응용 계층은 OSI 의 L5~L7 을 묶은 것입니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 845 AND order_index = 2);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 845, 3, '층마다 쓰는 주소', '한 서버의 웹 서비스에 접속할 때 쓰는 세 가지 "주소" 를 층에 맞게 짝지은 것은?', '같은 망 안에서 다음 장비를 찾는 주소, 망을 넘어 목적지를 찾는 주소, 그 서버 안에서 프로그램을 찾는 번호입니다.', NULL, NULL, '[]', 'choice', '["MAC 은 전송, IP 는 링크, 포트는 응용 계층", "MAC 은 인터넷, IP 는 응용, 포트는 링크 계층", "셋 다 인터넷 계층의 주소다", "MAC 은 링크, IP 는 인터넷, 포트는 전송 계층"]', 3, 'MAC 은 같은 링크(스위치 망) 안에서 다음 장비를 찾고, IP 는 라우터를 넘어 목적지 호스트를 찾고, 포트는 그 호스트 안의 프로그램(소켓)을 찾습니다. 그래서 패킷이 라우터를 지날 때마다 MAC 은 바뀌지만 IP 는 (NAT 가 없다면) 그대로입니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 845 AND order_index = 3);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 845, 4, '라우터를 지나면 바뀌는 것', '노트북에서 다른 망의 서버로 가는 패킷이 라우터 하나를 지났습니다. NAT 가 없다면 라우터를 지나며 **바뀌는** 것은?', '라우터는 받은 프레임을 벗기고 다음 링크용 프레임에 다시 담습니다.', NULL, NULL, '[]', 'choice', '["출발지·목적지 IP 주소", "목적지 포트 번호", "출발지·목적지 MAC 주소", "HTTP 요청의 Host 헤더"]', 2, '라우터는 IP 머리말을 보고 다음 장비를 정한 뒤, 새 이더넷 프레임에 담아 보냅니다. 그래서 MAC 은 홉마다 바뀌고, IP 와 포트, 그 위의 내용은 그대로입니다(TTL 만 1 줄어듭니다).', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 845 AND order_index = 4);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 845, 5, '장비가 보는 층', '다음 중 짝이 **잘못된** 것은?', '각 장비가 무엇을 보고 길을 정하는지 떠올려 보세요.', NULL, NULL, '[]', 'choice', '["스위치: 목적지 MAC 을 보고 포트를 고른다", "라우터: TCP 포트를 보고 다음 장비를 정한다", "라우터: 목적지 IP 로 경로 표를 찾는다", "L7 부하 분산기: HTTP 경로·헤더를 보고 서버를 고른다"]', 1, '라우터는 L3 장비로 목적지 IP 와 경로 표로 다음 장비를 정합니다. 포트를 보는 것은 방화벽·L4 부하 분산기 같은 장비입니다. 스위치는 L2 장비로 MAC 주소 표를 봅니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 845 AND order_index = 5);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 845, 6, '캡슐화에서 부르는 이름', '응용 데이터가 아래로 내려가며 머리말이 붙을 때, 전송·인터넷·링크 계층에서 흔히 부르는 이름을 순서대로 고르세요.', '이더넷 위에서 오가는 것은 "프레임", IP 의 단위는 "패킷" 이라고 부릅니다.', NULL, NULL, '[]', 'choice', '["세그먼트(TCP) → 패킷 → 프레임", "프레임 → 패킷 → 세그먼트", "패킷 → 세그먼트 → 프레임", "세그먼트 → 프레임 → 패킷"]', 0, 'TCP 가 데이터를 나눈 단위는 세그먼트(UDP 는 데이터그램), IP 머리말이 붙으면 패킷, 이더넷 머리말과 꼬리가 붙으면 프레임입니다. 받는 쪽은 반대로 하나씩 벗깁니다(역캡슐화).', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 845 AND order_index = 6);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 845, 7, 'MTU 와 머리말', '이더넷의 MTU 가 1500 바이트입니다. IP 머리말 20 바이트와 TCP 머리말 20 바이트(옵션 없음)를 빼면 한 프레임에 담을 수 있는 TCP 데이터는 최대 몇 바이트일까요?', 'MTU 는 IP 패킷 전체(IP 머리말 포함)의 최대 크기입니다.', NULL, NULL, '[]', 'choice', '["1500", "1480", "1518", "1460"]', 3, '1500 − 20(IP) − 20(TCP) = 1460 바이트로, 이것이 흔히 보는 MSS 입니다. 터널(VXLAN·VPN)처럼 머리말이 더 붙으면 담을 수 있는 양이 줄어 MTU 문제가 생깁니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 845 AND order_index = 7);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 845, 8, '모두에게, 일부에게, 한 명에게', '같은 망의 **모든** 호스트가 받도록 보내는 방식과 그 예로 알맞은 것은?', 'ARP 요청은 "이 IP 가진 사람?" 을 모두에게 묻습니다.', NULL, NULL, '[]', 'choice', '["유니캐스트: ARP 요청", "멀티캐스트: 웹 브라우저의 HTTP 요청", "브로드캐스트: ARP 요청(목적지 MAC ff:ff:ff:ff:ff:ff)", "브로드캐스트: 라우터를 넘어 인터넷 전체에 퍼지는 패킷"]', 2, '브로드캐스트는 같은 링크(브로드캐스트 도메인)의 모두에게 가고 라우터를 넘지 않습니다. 멀티캐스트는 그룹에 가입한 호스트에게만(예: VRRP, mDNS), 유니캐스트는 한 대에게 갑니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 845 AND order_index = 8);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 845, 9, '층과 대표 프로토콜', '프로토콜이 속한 계층을 빈칸에 채우세요.', '프로그램끼리 주고받는 말과, 포트로 프로그램을 구분해 실어 나르는 층입니다.', NULL, NULL, '[]', 'fill', '["응용", "전송", "인터넷", "링크"]', NULL, 'HTTP·DNS·SSH 는 응용 계층의 프로토콜이고 TCP·UDP 위에서 돕니다. IP·ICMP 는 인터넷 계층, 이더넷·ARP 는 링크 계층에서 다룹니다(ARP 는 IP 와 MAC 사이를 잇는 링크 쪽 프로토콜입니다).', '[0, 1]', 'HTTP·DNS·SSH = {0} 계층, TCP·UDP = {1} 계층', NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 845 AND order_index = 9);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 845, 10, 'IP 머리말의 홉 제한', '패킷이 라우터를 하나 지날 때마다 1 씩 줄고 0 이 되면 버려지는 IP 머리말의 값을 빈칸에 채우세요.', 'traceroute 가 이 값을 1, 2, 3… 으로 늘려 가며 경로를 찾습니다.', NULL, NULL, '[]', 'fill', '["TTL", "MSS", "MTU", "SYN"]', NULL, 'TTL(Time To Live, IPv6 는 Hop Limit)은 길을 잃은 패킷이 영원히 돌지 않게 합니다. 0 이 되면 라우터가 버리고 ICMP Time Exceeded 를 돌려주는데, traceroute 는 그 응답으로 홉을 알아냅니다.', '[0]', 'IP 머리말의 {0}', NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 845 AND order_index = 10);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 845, 11, '보내는 쪽의 캡슐화 순서', '브라우저가 웹 요청을 보낼 때 데이터가 만들어지고 포장되는 순서대로 놓으세요.', '위(프로그램)에서 아래(선)로 내려갑니다.', NULL, NULL, '[]', 'order', '["IP 머리말(출발지·목적지 IP)을 붙여 패킷이 된다", "HTTP 요청(GET / ...)이 만들어진다", "이더넷 머리말(다음 장비의 MAC)을 붙여 프레임이 된다", "TCP 머리말(출발지·목적지 포트)을 붙여 세그먼트가 된다"]', NULL, '응용 데이터(HTTP) → TCP 세그먼트(포트) → IP 패킷(주소) → 이더넷 프레임(MAC) 순으로 아래로 내려가며 머리말이 붙습니다. 받는 서버는 프레임 → 패킷 → 세그먼트 → HTTP 순으로 하나씩 벗깁니다.', '[1, 3, 0, 2]', NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 845 AND order_index = 11);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 845, 12, '"접속이 안 돼요" 를 층으로 나눠 보기', '서버에 접속이 안 된다는 신고를 받았습니다. 아래 층부터 위로 차례로 확인하도록 놓으세요.', '선과 주소가 살아야 포트가 의미 있고, 포트가 열려야 프로그램의 응답을 볼 수 있습니다.', NULL, NULL, '[]', 'order', '["TCP 포트가 열리는지 본다 (nc -zv 주소 포트)", "링크가 올라와 있고 주소가 있는지 본다 (ip -br addr)", "HTTP 응답 코드를 본다 (curl -I)", "목적지 IP 까지 닿는지 본다 (ping, ip route get)"]', NULL, '링크·주소(L2·L3 준비) → IP 로 닿는지(L3) → 포트가 열리는지(L4) → 프로그램의 응답(L7) 순으로 보면, 어느 층에서 끊겼는지 빠르게 좁힐 수 있습니다. 이 순서는 뒤의 장애 상황집에서 계속 씁니다.', '[1, 3, 0, 2]', NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 845 AND order_index = 12);
