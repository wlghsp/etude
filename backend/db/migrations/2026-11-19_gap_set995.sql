-- 세트 995. 여러 번 실행해도 안전하다 (NOT EXISTS 가드). 원본: scripts/content-gen 의 세트 정의(502~504 는 gen_pilot_sets.py, 그 밖은 new_sets/set995.py). 새 설치는 02_content_snapshot.sql. docs/specs/spec_pilot_gap_sets.md
INSERT INTO quest_set (id, title, description, sandbox_type, category)
SELECT 995, '데이터센터 망 설계: 3계층과 spine-leaf, 오버서브스크립션 계산, ECMP 와 한 흐름의 한계, 장애 때 남는 대역, 이중 연결', '서버 수백 대가 모인 데이터센터의 망이 왜 지금 모양이 되었는지 문제로 익힙니다. 예전 3계층 구조와 spine-leaf 의 차이, 서버 사이(동서) 트래픽, 위로 나가는 대역이 아래보다 얼마나 좁은지(오버서브스크립션) 계산, 같은 비용의 여러 길에 흐름을 나누는 ECMP 와 그 한계, 스위치 한 대가 죽었을 때 남는 대역, 서버를 두 스위치에 이중으로 연결하는 이유를 다룹니다.', 'quiz', '네트워크'
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest_set WHERE id = 995);
UPDATE quest_set SET display_order = 0, unit_id = (SELECT id FROM unit WHERE id = 47), icon = '🏢' WHERE id = 995;
ALTER TABLE quest_set ADD COLUMN IF NOT EXISTS use_case VARCHAR(255) NULL;
UPDATE quest_set SET use_case = '"랙 사이 복사가 왜 이것밖에 안 나오나", "스위치 한 대 점검하면 얼마나 느려지나", "서버를 두 스위치에 꽂아야 하나" 같은 질문에 네트워크 팀과 같은 말로 이야기하는 데 써요.' WHERE id = 995;

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 995, 1, '트래픽 방향이 바뀌었다', '예전 데이터센터는 코어·분배·접근의 3계층 트리 구조가 흔했습니다. spine-leaf 구조가 널리 쓰이게 된 가장 큰 이유는?', '요즘 서비스에서 트래픽이 주로 사용자↔서버(남북)인지, 서버↔서버(동서)인지 생각해 보세요.', NULL, NULL, '[]', 'choice', '["인터넷 사용자 수가 줄었기 때문", "스위치 한 대의 포트 수가 줄었기 때문", "서버끼리 주고받는 동서 트래픽이 늘었기 때문", "방화벽을 없애기 위해서"]', 2, '마이크로서비스·분산 저장소·DB 복제처럼 서버끼리 주고받는 트래픽이 많아지면, 트리 위쪽으로 몰려 올라가는 3계층은 위쪽 링크가 병목이 되고 경로 길이도 제각각입니다. spine-leaf 는 모든 leaf 가 모든 spine 에 연결되어 어느 두 서버 사이든 leaf→spine→leaf 로 같은 홉 수를 거칩니다. 그래서 지연을 예측하기 쉽고 여러 길에 나눠 보낼 수 있습니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 995 AND order_index = 1);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 995, 2, 'leaf 와 spine 이 하는 일', 'spine-leaf 구조에서 연결 규칙으로 알맞은 것은?', '어느 두 서버든 같은 홉 수가 되려면 스위치들을 어떻게 이어야 할지 생각해 보세요.', NULL, NULL, '[]', 'choice', '["spine 끼리 서로 빠짐없이 모두 연결한다", "서버는 leaf 에, leaf 는 모든 spine 에 연결", "서버를 spine 에 바로 연결해 홉을 줄인다", "leaf 끼리 고리 모양으로 이어 둔다"]', 1, 'leaf(랙 위 스위치, ToR)는 서버를 받고, 위로는 모든 spine 에 하나씩 링크를 둡니다. spine 은 leaf 사이를 이어 주기만 해서 spine 끼리, leaf 끼리는 잇지 않습니다. 그래서 랙이 늘면 leaf 를, 랙 사이 대역이 모자라면 spine 을 더하는 식으로 옆으로 넓힙니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 995 AND order_index = 2);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 995, 3, '오버서브스크립션 계산', 'leaf 한 대에 서버 48대가 25G 로 연결되어 있고, 위로는 100G 링크 4개로 spine 에 연결됩니다. 이 leaf 의 오버서브스크립션 비율은?', '비율이 3 : 1 이면 위로 나가는 길이 아래보다 3배 좁다는 뜻입니다.', NULL, NULL, '[]', 'choice', '["3 : 1", "1 : 3", "12 : 1", "1 : 1"]', 0, '아래는 48 × 25G = 1200G, 위는 4 × 100G = 400G 이므로 1200 ÷ 400 = 3 : 1 입니다. 모든 서버가 동시에 랙 밖으로 최대로 보내면 위쪽이 3배 모자란다는 뜻입니다. 모든 서버가 동시에 꽉 채워 보내는 일은 드물어서 보통 2:1~4:1 정도로 설계합니다. 저장소·학습 클러스터처럼 랙 사이 트래픽이 많으면 1:1 에 가깝게 맞춥니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 995 AND order_index = 3);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 995, 4, 'spine 한 대를 점검하면', 'leaf 마다 spine 4대에 하나씩 100G 링크가 있습니다. 점검을 위해 spine 한 대를 빼면, leaf 하나가 랙 밖으로 쓸 수 있는 대역은?', '각 leaf 가 spine 마다 링크를 하나씩 갖고 있다는 점에서 계산해 보세요.', NULL, NULL, '[]', 'choice', '["400G 그대로 유지된다", "그 spine 에 붙은 랙 전체가 끊긴다", "200G 로 절반이 된다", "300G 로 줄고 통신은 이어진다"]', 3, 'spine 하나가 빠지면 각 leaf 의 위쪽 링크 4개 중 1개만 사라져 대역이 3/4 로 줄 뿐, 남은 spine 으로 통신은 계속됩니다. spine 수가 많을수록 한 대가 빠질 때 줄어드는 비율이 작아집니다(spine 8대면 1/8). 그래서 점검 전에는 남은 대역으로 지금 트래픽을 감당할 수 있는지 먼저 봅니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 995 AND order_index = 4);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 995, 5, 'ECMP 가 흐름을 나누는 방법', 'leaf 에서 다른 랙으로 가는 길이 spine 4개를 거쳐 같은 비용으로 4개 있습니다. ECMP 는 보통 패킷을 어떻게 나눠 보내나요?', '한 TCP 연결의 패킷이 서로 다른 길로 가면 도착 순서가 어떻게 될지 생각해 보세요.', NULL, NULL, '[]', 'choice', '["패킷마다 돌아가며 네 길에 번갈아 보낸다", "가장 한가한 길을 매 패킷 새로 고른다", "주소·포트 등을 해시해 한 흐름은 한 길로 보낸다", "첫 번째 길만 쓰고 나머지는 대기시킨다"]', 2, '대부분의 장비는 출발·도착 주소, 포트, 프로토콜(5-튜플)을 해시해서 길을 고릅니다. 그래서 같은 연결의 패킷은 늘 같은 길로 가고 순서가 뒤바뀌지 않습니다. 패킷마다 번갈아 보내면 순서가 섞여 TCP 가 재전송을 일으킬 수 있습니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 995 AND order_index = 5);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 995, 6, '큰 파일 복사 하나가 느린 이유', '두 랙 사이에 spine 을 거치는 100G 길이 4개 있는데, 서버 두 대 사이의 큰 파일 복사(TCP 연결 하나)가 100G 를 넘지 못합니다. 이유로 알맞은 것은?', '앞 문제에서 ECMP 가 길을 고르는 단위를 떠올려 보세요.', NULL, NULL, '[]', 'choice', '["spine 이 패킷을 일부러 버리기 때문", "ECMP 는 흐름 단위라 연결 하나는 길 하나만 쓴다", "복사 프로그램이 UDP 를 쓰기 때문", "leaf 가 트래픽을 반으로 줄이기 때문"]', 1, '연결 하나는 해시가 같아 한 길(한 링크)만 쓰므로, 그 링크 속도가 상한입니다. 연결을 여러 개로 나눠 보내면(병렬 스트림) 해시가 달라져 여러 길에 퍼질 수 있습니다. 반대로 큰 흐름 몇 개가 우연히 같은 길에 몰리면 다른 길이 비어 있어도 한 링크만 붐빌 수 있습니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 995 AND order_index = 6);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 995, 7, '서버를 leaf 두 대에 연결하는 이유', '랙마다 leaf 를 두 대 두고, 서버의 NIC 두 개를 서로 다른 leaf 에 하나씩 연결했습니다. 이렇게 하는 가장 큰 이유는?', 'leaf 한 대만 있는 랙에서 그 leaf 를 재부팅하면 랙 안 서버들은 어떻게 될지 생각해 보세요.', NULL, NULL, '[]', 'choice', '["leaf 한 대가 빠져도 서버가 끊기지 않게", "서버의 IP 주소를 두 개로 늘리려고", "필요한 spine 의 수를 줄이려고", "VLAN 을 쓰지 않아도 되게 하려고"]', 0, 'leaf 가 한 대뿐이면 그 스위치가 랙 전체의 단일 장애점이 되어 펌웨어 업그레이드 때마다 랙이 통째로 끊깁니다. 두 leaf 에 나눠 연결하고, 서버 쪽은 본딩(active-backup 또는 두 스위치가 하나처럼 동작하는 MLAG 위의 LACP)으로 묶으면 한쪽이 빠져도 통신이 이어집니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 995 AND order_index = 7);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 995, 8, '장애를 빨리 알아채기', 'spine 과 leaf 사이 링크가 광 모듈 문제로 패킷만 버리고 링크 표시등은 켜져 있습니다. 라우팅 프로토콜이 이 길을 빨리 빼게 하려고 함께 쓰는 것은?', '링크 표시는 살아 있으니, 패킷이 실제로 오가는지를 짧은 간격으로 확인하는 장치가 필요합니다.', NULL, NULL, '[]', 'choice', '["라우팅 테이블을 손으로 지운다", "MTU 를 크게 늘린다", "ARP 캐시 유지 시간을 늘린다", "BFD 로 짧은 간격의 생존 확인"]', 3, 'BFD(Bidirectional Forwarding Detection)는 이웃과 수십~수백 ms 간격으로 작은 패킷을 주고받아, 응답이 끊기면 바로 라우팅 프로토콜에 알립니다. 라우팅 프로토콜 자체의 기본 타이머(수 초~수십 초)보다 훨씬 빨리 그 길을 빼고 ECMP 의 다른 길로 옮길 수 있습니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 995 AND order_index = 8);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 995, 9, '데이터센터 안에서 BGP 를 쓰는 이유', '큰 데이터센터에서 leaf 와 spine 사이 경로 교환에 BGP 를 쓰는 경우가 많습니다. 그 이유로 알맞은 것은?', 'BGP 를 인터넷에서만 쓰는 프로토콜로 볼 필요는 없습니다. 장비 수천 대에서 어떤 성질이 유리할지 보세요.', NULL, NULL, '[]', 'choice', '["OSPF 보다 수렴이 항상 빠르기 때문", "설정 없이 이웃을 자동으로 찾기 때문", "단순하고 규모가 커도 안정적이며 ECMP 를 지원해서", "라우터 안에 방화벽 기능이 들어 있기 때문"]', 2, 'BGP 는 이웃과 필요한 경로만 주고받고 망 전체 지도를 매번 다시 계산하지 않아 장비가 수천 대여도 안정적입니다. leaf 마다 고유한 AS 번호를, spine 들에는 같은 AS 번호를 주고 여러 경로를 ECMP 로 함께 쓰는 설계가 RFC 7938 에 정리되어 있습니다. ECMP 자체는 OSPF 도 지원하므로 핵심 이유는 단순함과 규모에서의 안정성입니다. 기본 타이머는 느려서 보통 BFD 와 함께 씁니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 995 AND order_index = 9);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 995, 10, 'BGP 이웃에 BFD 켜기', 'FRR 로 운영하는 leaf 의 BGP 설정입니다. spine 과의 이웃 관계에 빠른 장애 감지를 켜는 줄의 빈칸을 채우세요.', '앞에서 "링크는 켜져 있는데 패킷만 버리는" 장애를 빨리 알아채던 장치의 이름입니다.', NULL, NULL, '[]', 'fill', '["bfd", "keepalive", "multipath", "timers"]', NULL, '`neighbor <주소> bfd` 는 그 이웃과 BFD 세션을 함께 열어, BFD 가 끊김을 알리면 BGP 가 바로 이웃을 내리고 그 길을 뺍니다. `timers` 는 BGP 자체의 keepalive·hold 시간(초 단위)을 바꾸는 것이라 BFD 만큼 빠르지 않습니다. leaf 는 65101 처럼 고유 AS, spine 들은 65000 처럼 같은 AS 를 쓰는 RFC 7938 식 배치입니다.', '[0]', 'router bgp 65101
 neighbor 10.1.0.1 remote-as 65000
 neighbor 10.1.0.1 {0}', NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 995 AND order_index = 10);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 995, 11, 'spine 하나를 안전하게 점검하는 순서', '운영 중인 spine 한 대의 펌웨어를 올리려 합니다. 무엇이든 바꾸기 전에 남은 대역부터 따지는 것을 원칙으로, 서비스 영향 없이 진행하는 순서로 놓으세요.', '재부팅하는 순간 그 spine 을 지나는 연결이 몇 개나 남아 있어야 할지 생각해 보세요.', NULL, NULL, '[]', 'order', '["펌웨어를 올리고 재부팅한다", "남은 spine 들로 지금 트래픽을 감당할 수 있는지 확인한다", "경로를 다시 광고하고 트래픽이 돌아오는지 본다", "이 spine 의 경로 광고를 줄여 트래픽을 다른 spine 으로 옮긴다", "이 spine 을 지나는 트래픽이 0 에 가까운지 확인한다"]', NULL, '먼저 남은 spine 의 대역으로 지금 트래픽을 감당할 수 있는지 계산합니다. 그다음 BGP 경로를 덜 선호되게 하거나(AS 경로 늘리기 등) 유지보수 모드로 트래픽을 빼고, 실제로 비었는지 인터페이스 카운터로 확인한 뒤 작업합니다. 끝나면 경로를 되돌리고 트래픽이 고르게 돌아오는지 봅니다. 바로 재부팅하면 ECMP 가 길을 다시 계산하는 동안 연결 일부가 끊깁니다.', '[1, 3, 4, 0, 2]', NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 995 AND order_index = 11);
