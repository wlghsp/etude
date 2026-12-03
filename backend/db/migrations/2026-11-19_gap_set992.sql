-- 세트 992. 여러 번 실행해도 안전하다 (NOT EXISTS 가드). 원본: scripts/content-gen 의 세트 정의(502~504 는 gen_pilot_sets.py, 그 밖은 new_sets/set992.py). 새 설치는 02_content_snapshot.sql. docs/specs/spec_pilot_gap_sets.md
INSERT INTO quest_set (id, title, description, sandbox_type, category)
SELECT 992, '라우팅 프로토콜: 거리 벡터와 링크 상태, OSPF 비용과 영역, BGP 와 AS, 관리 거리, 재분배', '라우터들이 길을 스스로 배우는 방법을 문제로 익힙니다. 이웃에게 들은 거리를 믿는 거리 벡터와 지도 전체를 그려 계산하는 링크 상태의 차이, OSPF 의 비용과 영역, 조직(AS) 사이를 잇는 BGP 의 경로 선택, 같은 목적지를 여러 출처에서 배웠을 때 무엇을 고르는지(관리 거리와 최장 일치), 재분배가 만드는 루프를 다룹니다.', 'quiz', '네트워크'
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest_set WHERE id = 992);
UPDATE quest_set SET display_order = 0, unit_id = (SELECT id FROM unit WHERE id = 47), icon = '🗺️' WHERE id = 992;
ALTER TABLE quest_set ADD COLUMN IF NOT EXISTS use_case VARCHAR(255) NULL;
UPDATE quest_set SET use_case = '"회선 하나가 끊겼는데 왜 우회가 늦었나", "같은 대역이 두 군데서 광고된다", "인터넷 쪽 경로가 갑자기 바뀌었다" 같은 이야기를 네트워크 팀과 나눌 때 바탕이 돼요.' WHERE id = 992;

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 992, 1, '정적 경로와 동적 라우팅', '지사 하나에 회선이 하나뿐이면 정적 경로로 충분합니다. 동적 라우팅 프로토콜이 꼭 필요해지는 경우는?', '사람이 경로를 손으로 적어 두면 무엇이 바뀔 때 곤란해질지 생각해 보세요.', NULL, NULL, '[]', 'choice', '["목적지 대역이 하나뿐인 작은 지사일 때", "라우터의 메모리를 아껴야 할 때", "경로를 바꾸지 않고 늘 같게 두고 싶을 때", "우회 회선이 있어 장애 때 길을 스스로 바꿔야 할 때"]', 3, '동적 라우팅은 이웃과 정보를 주고받아 링크가 끊기면 다른 길을 계산해 자동으로 바꿉니다. 회선이 여럿이고 망이 클수록 손으로 관리하기 어렵기 때문에 씁니다. 대신 CPU·메모리와 프로토콜 트래픽을 쓰고, 설정이 잘못되면 잘못된 경로가 퍼질 수도 있습니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 992 AND order_index = 1);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 992, 2, '거리 벡터와 링크 상태', '거리 벡터(RIP 등)와 링크 상태(OSPF·IS-IS) 방식의 가장 큰 차이는?', '라우터가 망 전체를 알고 있는지, 이웃의 말만 듣는지로 나눠 보세요.', NULL, NULL, '[]', 'choice', '["거리 벡터는 지도 전체를 그리고, 링크 상태는 이웃의 거리만 믿는다", "거리 벡터는 IPv6 전용, 링크 상태는 IPv4 전용이다", "거리 벡터는 이웃이 알려 준 거리만 믿고, 링크 상태는 전체 지도로 계산한다", "거리 벡터는 AS 사이에서, 링크 상태는 AS 안에서만 쓴다"]', 2, '거리 벡터 라우터는 "그 목적지까지 내 거리는 얼마" 라는 이웃의 표를 받아 자기 표를 고칩니다(벨만-포드). 링크 상태 라우터는 모든 라우터가 자기 링크 정보(LSA)를 퍼뜨려 같은 지도(LSDB)를 갖고, 각자 최단 경로(다익스트라)를 계산합니다. 링크 상태가 장애에 빨리 수렴하고, 대신 메모리·계산이 더 듭니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 992 AND order_index = 2);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 992, 3, '무한대까지 세기', '거리 벡터 망에서 한 대역이 사라졌는데, 두 라우터가 서로 "내가 그쪽으로 간다" 며 거리 숫자만 하나씩 키우는 현상이 생겼습니다. 이를 줄이는 대표적인 방법은?', '어떤 경로를 배운 방향으로 그 경로를 다시 알려 주면 무슨 일이 생길지 생각해 보세요.', NULL, NULL, '[]', 'choice', '["거리 값의 최댓값을 없애 끝까지 세게 둔다", "배운 쪽으로는 그 경로를 다시 알리지 않는다", "이웃을 늘려 경로 정보를 더 자주 받는다", "업데이트 간격을 늘려 표를 덜 바꾼다"]', 1, '스플릿 호라이즌은 어떤 경로를 배운 인터페이스로는 그 경로를 다시 광고하지 않게 해, 둘이 서로를 믿고 도는 고리를 막습니다(사라진 경로를 거리 무한으로 알리는 poison reverse 도 함께 씁니다). RIP 는 16 을 무한으로 정해 끝없이 세지 않게 합니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 992 AND order_index = 3);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 992, 4, 'OSPF 가 길을 고르는 기준', 'OSPF 라우터에서 목적지로 가는 길이 둘입니다. 1G 링크 두 개를 지나는 길과, 10G 링크 세 개를 지나는 길입니다. 기준 대역폭은 100G 로 올려 두었습니다(1G 링크 비용 100, 10G 링크 비용 10). OSPF 는 어떻게 고를까요?', 'OSPF 는 홉 수가 아니라 링크마다 붙은 숫자를 더합니다. 그 숫자는 대역폭이 클수록 작습니다.', NULL, NULL, '[]', 'choice', '["링크 비용의 합이 작은 쪽을 고른다", "지나는 라우터 수가 적은 쪽을 고른다", "먼저 알게 된 쪽을 끝까지 계속 쓴다", "두 길에 트래픽을 항상 반씩 나눈다"]', 0, 'OSPF 비용은 보통 기준 대역폭 ÷ 링크 대역폭으로 정하고, 경로 비용은 지나는 링크 비용의 합입니다. 그래서 이 문제에서는 홉이 많아도 10G 쪽(합 30)이 1G 쪽(합 200)을 이깁니다. 기준 대역폭이 100Mb 로 남아 있으면 1G·10G·100G 가 모두 비용 1 이 되므로 기준 값을 올려 둬야 합니다. 비용이 같은 길이 여럿이면 함께 씁니다(ECMP).', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 992 AND order_index = 4);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 992, 5, 'OSPF 영역을 나누는 이유', '라우터 수백 대인 망에서 OSPF 를 여러 영역(area)으로 나누고, 모든 영역을 영역 0 에 붙입니다. 이렇게 하는 가장 큰 이유는?', '링크 하나가 흔들릴 때 그 소식을 누가 받고 누가 다시 계산해야 하는지 생각해 보세요.', NULL, NULL, '[]', 'choice', '["영역마다 다른 IP 버전을 쓰려고", "영역 사이에는 경로를 전혀 주고받지 않으려고", "영역 0 만 BGP 와 이야기하게 하려고", "링크 변화의 전파와 재계산을 영역 안으로 줄이려고"]', 3, '링크 단위의 상세 지도(토폴로지)는 영역 밖으로 나가지 않고, 다른 영역에는 경로 정보만 넘어갑니다. 영역 경계에서 요약(area range)을 설정하면 바깥에 보이는 변화가 더 줄어듭니다. 그래서 링크가 흔들려도 다른 영역은 전체 SPF 를 다시 돌릴 필요가 없고, LSDB 와 계산 부담이 줄어듭니다. 영역 사이 트래픽은 반드시 백본인 영역 0 을 지나도록 설계해 루프를 막습니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 992 AND order_index = 5);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 992, 6, 'BGP 가 쓰이는 곳', 'OSPF 를 회사 안에서 쓰는데, 인터넷 회선 두 곳(통신사 둘)과 경로를 주고받을 때는 BGP 를 씁니다. 그 이유로 알맞은 것은?', '내부 프로토콜은 "가장 빠른 길" 을 고르지만, 조직 사이에서는 무엇이 더 중요할까요?', NULL, NULL, '[]', 'choice', '["BGP 가 OSPF 보다 장애를 더 빨리 감지해서", "통신사 장비는 OSPF 를 지원하지 않아서", "조직(AS) 사이에서 정책대로 경로를 고르고 알리려고", "BGP 는 경로 계산에 대역폭만 보기 때문에"]', 2, 'BGP 는 자율 시스템(AS) 사이의 라우팅 프로토콜로, 비용보다 "어느 이웃에게 무엇을 받아 무엇을 알릴지" 라는 정책을 다룹니다. AS 안은 OSPF 같은 IGP, AS 사이는 BGP 가 맡습니다. BGP 는 TCP 위에서 이웃과 세션을 맺고, 기본 설정에서는 장애 감지가 IGP 보다 느려 BFD 를 덧붙이기도 합니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 992 AND order_index = 6);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 992, 7, 'BGP 가 루프를 막는 방법', 'BGP 경로에는 지나온 AS 번호 목록(AS_PATH)이 붙어 다닙니다. 라우터가 받은 경로의 AS_PATH 에 **자기 AS 번호**가 들어 있으면 어떻게 할까요?', '자기 번호가 있다는 것은 이 경로가 이미 우리를 거쳐 갔다는 뜻입니다.', NULL, NULL, '[]', 'choice', '["가장 좋은 경로로 골라 쓴다", "루프로 보고 그 경로를 버린다", "자기 번호를 지우고 다시 알린다", "자기 번호를 한 번 더 붙여 다시 알린다"]', 1, '그래서 BGP 를 경로 벡터 프로토콜이라 부릅니다. 지나온 AS 목록으로 루프를 막고, 다른 조건이 같으면 AS_PATH 가 짧은 경로를 고릅니다. 실제 선택은 LOCAL_PREF(높을수록), AS_PATH 길이, MED 등 여러 속성을 정해진 순서대로 비교합니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 992 AND order_index = 7);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 992, 8, '같은 대역을 여러 곳에서 배웠을 때', '라우터가 `10.20.0.0/16` 을 정적 경로, OSPF, 외부 BGP(eBGP) 세 곳에서 모두 배웠습니다. 기본 관리 거리(정적 1, eBGP 20, OSPF 110)를 쓰는 라우터는 어느 것을 라우팅 테이블에 넣을까요?', '관리 거리는 "이 출처를 얼마나 믿나" 를 숫자로 나타내며, 작을수록 믿습니다.', NULL, NULL, '[]', 'choice', '["정적 경로", "OSPF 경로", "eBGP 경로", "셋 모두 넣고 번갈아 쓴다"]', 0, '같은 접두어(같은 길이)를 여러 프로토콜에서 배우면 관리 거리가 가장 작은 출처를 고릅니다. 정적이 1 이라 이깁니다. 정적 경로를 백업으로만 쓰려면 관리 거리를 크게(예: 250) 줘 "떠 있는 정적 경로" 로 만듭니다. 리눅스 커널 자체는 관리 거리 대신 metric 으로 고르고, FRR 같은 데몬이 관리 거리로 골라 커널에 넣습니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 992 AND order_index = 8);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 992, 9, '관리 거리보다 먼저 보는 것', '라우팅 테이블에 OSPF 로 배운 `10.20.0.0/16` 과 정적 경로 `10.20.5.0/24` 가 있습니다. `10.20.5.9` 와 `10.20.9.9` 로 가는 패킷은 각각 어느 경로를 탈까요?', '패킷을 보낼 때 라우터는 먼저 목적지와 "가장 길게 맞는" 항목을 찾습니다.', NULL, NULL, '[]', 'choice', '["둘 다 관리 거리가 작은 /24 정적", "둘 다 범위가 넓은 /16 OSPF 경로", "5.9 는 /16 OSPF, 9.9 는 /24 정적", "5.9 는 /24 정적, 9.9 는 /16 OSPF"]', 3, '관리 거리는 같은 접두어끼리 무엇을 테이블에 넣을지 정할 때만 씁니다. 패킷을 보낼 때는 테이블에서 가장 길게 일치하는 항목(최장 일치)이 이깁니다. 10.20.5.9 는 /24 와 /16 모두에 들지만 /24 가 더 길고, 10.20.9.9 는 /16 에만 듭니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 992 AND order_index = 9);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 992, 10, '서로 재분배하다 생긴 루프', '두 라우터가 각각 OSPF 와 다른 프로토콜 사이에서 경로를 서로 재분배(redistribute)하도록 설정했더니, 어떤 대역이 두 프로토콜을 돌며 경로가 흔들리고 루프가 생겼습니다. 흔히 쓰는 예방책은?', '이미 한 번 넘겨준 경로인지 알아볼 표시가 있으면 어떨까요?', NULL, NULL, '[]', 'choice', '["재분배를 양쪽 모두 끄고 정적 경로만 쓴다", "두 프로토콜의 타이머를 같게 맞춘다", "재분배한 경로에 태그를 달아 되돌아오면 걸러 낸다", "OSPF 영역을 하나로 합친다"]', 2, '한쪽에서 넘긴 경로가 다른 쪽을 돌아 원래 프로토콜로 되돌아오면, 출처 정보가 사라져 더 좋은 경로처럼 보일 수 있습니다. 재분배할 때 경로에 태그를 붙이고, 반대 방향 재분배에서 그 태그를 걸러 내거나(route-map), 넘길 대역을 목록으로 제한합니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 992 AND order_index = 10);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 992, 11, 'BGP 가 쓰는 연결', 'BGP 이웃은 TCP 연결 위에서 경로를 주고받습니다. 방화벽에서 이웃 사이에 열어야 하는 포트는?', '잘 알려진 포트 번호 중 하나입니다. SSH 22, HTTP 80 처럼 BGP 에도 정해진 번호가 있습니다.', NULL, NULL, '[]', 'fill', '["179", "520", "89", "646"]', NULL, 'BGP 는 TCP 179 를 씁니다. 520 은 RIP(UDP), 89 는 OSPF 의 IP 프로토콜 번호(포트가 아님), 646 은 LDP 입니다. OSPF 는 TCP·UDP 를 쓰지 않고 IP 위에 바로 실립니다.', '[0]', 'TCP {0} 번 포트', NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 992 AND order_index = 11);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 992, 12, 'OSPF 가 경로를 만드는 순서', 'OSPF 라우터가 켜진 뒤 라우팅 테이블에 경로를 넣기까지의 순서로 놓으세요.', '먼저 누가 이웃인지 알아야 정보를 주고받을 수 있고, 지도가 있어야 계산할 수 있습니다.', NULL, NULL, '[]', 'order', '["최단 경로 계산(SPF) 결과를 라우팅 테이블에 넣는다", "이웃과 링크 상태 정보(LSA)를 주고받는다", "Hello 로 이웃을 찾는다", "모은 LSA 로 같은 지도(LSDB)를 만든다"]', NULL, 'Hello 로 이웃을 찾고(인터벌·영역 등이 맞아야 이웃이 된다) → LSA 를 주고받아 → 영역 안 모든 라우터가 같은 LSDB 를 갖고 → 각자 다익스트라로 최단 경로 트리를 계산해 라우팅 테이블에 넣습니다. 이웃이 안 맺어지면 MTU·Hello 간격·영역 번호·인증 불일치를 먼저 봅니다.', '[2, 1, 3, 0]', NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 992 AND order_index = 12);
