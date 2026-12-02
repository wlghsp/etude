-- 세트 843. 여러 번 실행해도 안전하다 (NOT EXISTS 가드). 원본: scripts/content-gen 의 세트 정의(502~504 는 gen_pilot_sets.py, 그 밖은 new_sets/set843.py). 새 설치는 02_content_snapshot.sql. docs/specs/spec_pilot_gap_sets.md
INSERT INTO quest_set (id, title, description, sandbox_type, category)
SELECT 843, '경로와 정책 라우팅 직접 다루기: 정적 경로, 기본 경로, 예비 경로 metric, 출발지별 경로, blackhole', '실습 서버에 장치 세 개(wan1·wan2·lan0)를 두고 경로를 직접 넣습니다. 정적 경로와 기본 경로 추가, metric 으로 예비 경로 두기, ip rule 과 경로 표 100 으로 사내망 출발 트래픽만 다른 회선으로 보내기, 최장 일치로 일부 대역만 버리는 blackhole 을 다루고, 커널이 실제로 고르는 길을 ip route get 으로 확인합니다.', 'linux-net', '네트워크'
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest_set WHERE id = 843);
UPDATE quest_set SET display_order = 863, unit_id = (SELECT id FROM unit WHERE id = 85), icon = '🧭' WHERE id = 843;
ALTER TABLE quest_set ADD COLUMN IF NOT EXISTS is_advanced BOOLEAN NOT NULL DEFAULT FALSE;
UPDATE quest_set SET is_advanced = TRUE WHERE id = 843;
ALTER TABLE quest_set ADD COLUMN IF NOT EXISTS use_case VARCHAR(255) NULL;
UPDATE quest_set SET use_case = '회선이 둘인 서버에서 대역별·출발지별로 나가는 길을 정하거나, 패킷이 엉뚱한 회선으로 나갈 때 원인을 찾을 때 써요.' WHERE id = 843;

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 843, 1, '정적 경로 넣기', '이 실습 서버에는 장치 세 개가 있습니다: `wan1`(203.0.113.10/24, 라우터 203.0.113.254), `wan2`(198.51.100.10/24, 라우터 198.51.100.254), `lan0`(사내망 10.60.0.1/24). `ip -br addr`, `ip route` 로 먼저 보세요.

협력사 대역 `192.0.2.0/24` 는 `wan1` 쪽 라우터 `203.0.113.254` 를 거쳐 가야 합니다. 이 경로를 넣고 `ip route get 192.0.2.10` 으로 확인하세요.', '`ip route add 대역 via 라우터주소` 입니다. 라우터 주소가 wan1 의 대역 안에 있으므로 장치는 커널이 알아서 고릅니다.', 'ip route get 192.0.2.10      # Network is unreachable
ip route add 192.0.2.0/24 via 203.0.113.254
ip route get 192.0.2.10

# via 의 라우터는 직접 닿는 대역(여기서는 wan1 의 203.0.113.0/24) 안에 있어야 한다. 아니면 Nexthop has invalid gateway 오류가 난다', '["sh", "-c", "ip link set lo up; ip link add wan1 type veth peer name wan1p; ip link add wan2 type veth peer name wan2p; ip link add lan0 type veth peer name lan0p; for d in wan1 wan1p wan2 wan2p lan0 lan0p; do ip link set $d up; done; ip addr add 203.0.113.10/24 dev wan1; ip addr add 198.51.100.10/24 dev wan2; ip addr add 10.60.0.1/24 dev lan0"]', '["sh", "-c", "( ip route get 192.0.2.10 2>/dev/null | grep -q ''via 203.0.113.254 dev wan1'' )"]', 'terminal', NULL, NULL, NULL, NULL, NULL, '[{"label": "192.0.2.10 은 wan1 의 라우터로 간다", "cmd": ["sh", "-c", "ip route get 192.0.2.10 2>/dev/null | grep -q ''via 203.0.113.254 dev wan1''"]}]', '[{"title": "ip-route(8)", "url": "https://man7.org/linux/man-pages/man8/ip-route.8.html"}, {"title": "ip-rule(8)", "url": "https://man7.org/linux/man-pages/man8/ip-rule.8.html"}]'
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 843 AND order_index = 1);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 843, 2, '기본 경로 넣기', '이 실습 서버에는 장치 세 개가 있습니다: `wan1`(203.0.113.10/24, 라우터 203.0.113.254), `wan2`(198.51.100.10/24, 라우터 198.51.100.254), `lan0`(사내망 10.60.0.1/24). `ip -br addr`, `ip route` 로 먼저 보세요.

`192.0.2.0/24` 경로는 이미 있습니다. 그 밖의 **모든 목적지**는 `wan1` 의 라우터 `203.0.113.254` 로 나가게 기본 경로를 넣으세요.', '기본 경로는 `default` 대역입니다. `ip route add default via ...`.', 'ip route get 8.8.8.8         # Network is unreachable
ip route add default via 203.0.113.254
ip route get 8.8.8.8

# default 는 0.0.0.0/0 과 같다. 더 길게 맞는 경로가 없을 때만 쓰인다', '["sh", "-c", "ip link set lo up; ip link add wan1 type veth peer name wan1p; ip link add wan2 type veth peer name wan2p; ip link add lan0 type veth peer name lan0p; for d in wan1 wan1p wan2 wan2p lan0 lan0p; do ip link set $d up; done; ip addr add 203.0.113.10/24 dev wan1; ip addr add 198.51.100.10/24 dev wan2; ip addr add 10.60.0.1/24 dev lan0; ip route add 192.0.2.0/24 via 203.0.113.254"]', '["sh", "-c", "( ip route get 8.8.8.8 2>/dev/null | grep -q ''via 203.0.113.254 dev wan1'' ) && ( ip route show 192.0.2.0/24 | grep -q ''via 203.0.113.254'' )"]', 'terminal', NULL, NULL, NULL, NULL, NULL, '[{"label": "8.8.8.8 은 wan1 의 라우터로 간다", "cmd": ["sh", "-c", "ip route get 8.8.8.8 2>/dev/null | grep -q ''via 203.0.113.254 dev wan1''"]}, {"label": "192.0.2.0/24 경로는 그대로다", "cmd": ["sh", "-c", "ip route show 192.0.2.0/24 | grep -q ''via 203.0.113.254''"]}]', '[{"title": "ip-route(8)", "url": "https://man7.org/linux/man-pages/man8/ip-route.8.html"}, {"title": "ip-rule(8)", "url": "https://man7.org/linux/man-pages/man8/ip-rule.8.html"}]'
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 843 AND order_index = 2);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 843, 3, '예비 기본 경로를 metric 으로 두기', '이 실습 서버에는 장치 세 개가 있습니다: `wan1`(203.0.113.10/24, 라우터 203.0.113.254), `wan2`(198.51.100.10/24, 라우터 198.51.100.254), `lan0`(사내망 10.60.0.1/24). `ip -br addr`, `ip route` 로 먼저 보세요.

기본 경로는 `wan1` 쪽입니다. `wan2` 쪽 라우터 `198.51.100.254` 를 **예비 기본 경로**로 넣되 **metric 200** 으로 두어 평소에는 `wan1` 이 쓰이게 하세요.', '같은 대역의 경로가 둘이면 metric 이 작은 쪽이 쓰입니다. `ip route add default via ... metric 200`.', 'ip route add default via 198.51.100.254 metric 200
ip route show default
ip route get 8.8.8.8

# metric 을 안 주면 0 이라 기존 기본 경로와 같은 순위가 되어 File exists 오류가 난다. 장애 때 wan1 경로를 지우거나 링크가 내려가면(ignore_routes_with_linkdown 설정에 따라) 예비 경로가 쓰인다', '["sh", "-c", "ip link set lo up; ip link add wan1 type veth peer name wan1p; ip link add wan2 type veth peer name wan2p; ip link add lan0 type veth peer name lan0p; for d in wan1 wan1p wan2 wan2p lan0 lan0p; do ip link set $d up; done; ip addr add 203.0.113.10/24 dev wan1; ip addr add 198.51.100.10/24 dev wan2; ip addr add 10.60.0.1/24 dev lan0; ip route add default via 203.0.113.254"]', '["sh", "-c", "( ip route show default | grep -q ''via 198.51.100.254 dev wan2 .*metric 200'' ) && ( ip route get 8.8.8.8 2>/dev/null | grep -q ''via 203.0.113.254 dev wan1'' )"]', 'terminal', NULL, NULL, NULL, NULL, NULL, '[{"label": "wan2 쪽 기본 경로가 metric 200 으로 있다", "cmd": ["sh", "-c", "ip route show default | grep -q ''via 198.51.100.254 dev wan2 .*metric 200''"]}, {"label": "평소에는 wan1 으로 나간다", "cmd": ["sh", "-c", "ip route get 8.8.8.8 2>/dev/null | grep -q ''via 203.0.113.254 dev wan1''"]}]', '[{"title": "ip-route(8)", "url": "https://man7.org/linux/man-pages/man8/ip-route.8.html"}, {"title": "ip-rule(8)", "url": "https://man7.org/linux/man-pages/man8/ip-rule.8.html"}]'
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 843 AND order_index = 3);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 843, 4, '사내망에서 나가는 것만 wan2 로 (정책 라우팅)', '이 실습 서버에는 장치 세 개가 있습니다: `wan1`(203.0.113.10/24, 라우터 203.0.113.254), `wan2`(198.51.100.10/24, 라우터 198.51.100.254), `lan0`(사내망 10.60.0.1/24). `ip -br addr`, `ip route` 로 먼저 보세요.

기본 경로는 `wan1` 입니다. 그런데 **사내망 `10.60.0.0/24` 에서 출발한** 트래픽은 계약상 `wan2`(라우터 `198.51.100.254`)로 나가야 합니다. 경로 표 **100** 에 `wan2` 쪽 기본 경로를 넣고, 사내망 출발 트래픽이 그 표를 보도록 **규칙(ip rule)** 을 넣으세요. 이 서버 자신의 트래픽은 계속 `wan1` 으로 나가야 합니다.', '`ip route add default via 198.51.100.254 table 100` 과 `ip rule add from 10.60.0.0/24 lookup 100` 입니다. 확인은 `ip route get 8.8.8.8 from 10.60.0.1` 로 출발지를 주어 봅니다.', 'ip route add default via 198.51.100.254 table 100
ip rule add from 10.60.0.0/24 lookup 100
ip rule
ip route get 8.8.8.8 from 10.60.0.1
ip route get 8.8.8.8

# 커널은 ip rule 을 번호(우선순위) 순으로 보고 맞는 규칙의 표에서 경로를 찾는다. 표 100 에 경로가 없으면 다음 규칙(main)으로 넘어간다', '["sh", "-c", "ip link set lo up; ip link add wan1 type veth peer name wan1p; ip link add wan2 type veth peer name wan2p; ip link add lan0 type veth peer name lan0p; for d in wan1 wan1p wan2 wan2p lan0 lan0p; do ip link set $d up; done; ip addr add 203.0.113.10/24 dev wan1; ip addr add 198.51.100.10/24 dev wan2; ip addr add 10.60.0.1/24 dev lan0; ip route add default via 203.0.113.254"]', '["sh", "-c", "( ip rule | grep -q ''from 10.60.0.0/24 lookup 100'' ) && ( ip route get 8.8.8.8 from 10.60.0.1 2>/dev/null | grep -q ''via 198.51.100.254 dev wan2'' ) && ( ip route get 8.8.8.8 2>/dev/null | grep -q ''via 203.0.113.254 dev wan1'' )"]', 'terminal', NULL, NULL, NULL, NULL, NULL, '[{"label": "사내망 출발 규칙이 표 100 을 본다", "cmd": ["sh", "-c", "ip rule | grep -q ''from 10.60.0.0/24 lookup 100''"]}, {"label": "사내망 출발은 wan2 로 나간다", "cmd": ["sh", "-c", "ip route get 8.8.8.8 from 10.60.0.1 2>/dev/null | grep -q ''via 198.51.100.254 dev wan2''"]}, {"label": "이 서버 자신의 트래픽은 wan1 으로 나간다", "cmd": ["sh", "-c", "ip route get 8.8.8.8 2>/dev/null | grep -q ''via 203.0.113.254 dev wan1''"]}]', '[{"title": "ip-route(8)", "url": "https://man7.org/linux/man-pages/man8/ip-route.8.html"}, {"title": "ip-rule(8)", "url": "https://man7.org/linux/man-pages/man8/ip-rule.8.html"}]'
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 843 AND order_index = 4);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 843, 5, '일부 대역만 버리기 (blackhole)', '이 실습 서버에는 장치 세 개가 있습니다: `wan1`(203.0.113.10/24, 라우터 203.0.113.254), `wan2`(198.51.100.10/24, 라우터 198.51.100.254), `lan0`(사내망 10.60.0.1/24). `ip -br addr`, `ip route` 로 먼저 보세요.

협력사 대역 `192.0.2.0/24` 경로가 있습니다. 그중 **`192.0.2.128/25`** 에서 이상한 트래픽이 와서, 그 대역으로 가는 응답을 이 서버가 **아예 내보내지 않게** 하려고 합니다. 그 대역만 **blackhole** 경로로 만드세요. 나머지 `192.0.2.0/25` 는 그대로 `wan1` 으로 가야 합니다.', '`ip route add blackhole 대역` 입니다. 경로는 가장 길게 맞는 것(최장 일치)이 이기므로 /25 가 /24 보다 먼저 쓰입니다. blackhole 대역에 `ip route get` 을 하면 오류가 나니 `ip route show` 로 확인하세요.', 'ip route add blackhole 192.0.2.128/25
ip route show 192.0.2.128/25
ip route get 192.0.2.10
ip route get 192.0.2.200   # 오류: 버리는 경로

# /25 가 /24 보다 길게 맞으므로 192.0.2.128~255 만 버려지고 나머지는 /24 경로를 탄다. 방화벽 없이 경로만으로 특정 대역을 끊는 방법이다', '["sh", "-c", "ip link set lo up; ip link add wan1 type veth peer name wan1p; ip link add wan2 type veth peer name wan2p; ip link add lan0 type veth peer name lan0p; for d in wan1 wan1p wan2 wan2p lan0 lan0p; do ip link set $d up; done; ip addr add 203.0.113.10/24 dev wan1; ip addr add 198.51.100.10/24 dev wan2; ip addr add 10.60.0.1/24 dev lan0; ip route add default via 203.0.113.254; ip route add 192.0.2.0/24 via 203.0.113.254"]', '["sh", "-c", "( ip route show 192.0.2.128/25 | grep -q ''^blackhole 192.0.2.128/25'' ) && ( ip route get 192.0.2.10 2>/dev/null | grep -q ''via 203.0.113.254 dev wan1'' ) && ( ip route show 192.0.2.0/24 | grep -q ''via 203.0.113.254'' )"]', 'terminal', NULL, NULL, NULL, NULL, NULL, '[{"label": "192.0.2.128/25 가 blackhole 이다", "cmd": ["sh", "-c", "ip route show 192.0.2.128/25 | grep -q ''^blackhole 192.0.2.128/25''"]}, {"label": "192.0.2.10 은 그대로 wan1 으로 간다", "cmd": ["sh", "-c", "ip route get 192.0.2.10 2>/dev/null | grep -q ''via 203.0.113.254 dev wan1''"]}, {"label": "192.0.2.0/24 경로는 지우지 않았다", "cmd": ["sh", "-c", "ip route show 192.0.2.0/24 | grep -q ''via 203.0.113.254''"]}]', '[{"title": "ip-route(8)", "url": "https://man7.org/linux/man-pages/man8/ip-route.8.html"}, {"title": "ip-rule(8)", "url": "https://man7.org/linux/man-pages/man8/ip-rule.8.html"}]'
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 843 AND order_index = 5);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 843, 6, '어느 경로가 쓰일까', '경로 표에 `default via 203.0.113.254`, `10.0.0.0/8 via 198.51.100.254`, `10.20.0.0/16 via 203.0.113.1` 이 있습니다. `10.20.5.9` 로 가는 패킷은 어디로 갈까요?', '여러 경로가 맞으면 가장 구체적인(긴) 것이 이깁니다.', NULL, NULL, '[]', 'choice', '["198.51.100.254 (10.0.0.0/8)", "203.0.113.254 (default)", "203.0.113.1 (10.20.0.0/16)", "먼저 넣은 경로"]', 2, '경로 선택은 최장 일치(longest prefix match)입니다. /16 이 /8·/0 보다 길게 맞으므로 203.0.113.1 로 갑니다. metric 은 같은 길이의 경로끼리 비교할 때 씁니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 843 AND order_index = 6);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 843, 7, '출발지에 따라 다른 표 보기', '`10.60.0.0/24` 에서 출발한 패킷이 경로 표 100 을 보게 하는 규칙입니다. 빈칸을 채우세요.', 'ip rule 의 동작은 "이 표를 찾아봐라" 입니다.', NULL, NULL, '[]', 'fill', '["lookup", "via", "dev", "metric"]', NULL, '`lookup 100`(또는 `table 100`)은 그 표에서 경로를 찾으라는 뜻입니다. via·dev·metric 은 ip route 에 쓰는 말입니다. 규칙은 `ip rule` 로 보고, 우선순위 번호가 작은 것부터 봅니다.', '[0]', 'ip rule add from 10.60.0.0/24 {0} 100', NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 843 AND order_index = 7);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 843, 8, '정책 라우팅을 넣는 순서', '사내망 출발 트래픽을 다른 회선으로 보내는 정책 라우팅을 운영 서버에 넣습니다. 순서대로 놓으세요.', '규칙이 가리킬 표가 먼저 채워져 있어야 합니다. 영구 설정은 확인 뒤입니다.', NULL, NULL, '[]', 'order', '["ip rule 로 사내망 출발 트래픽이 그 표를 보게 한다", "네트워크 설정 파일(netplan 등)에 같은 경로·규칙을 적어 재부팅 뒤에도 남게 한다", "새 경로 표(예: 100)에 다른 회선의 기본 경로를 넣는다", "ip route get 목적지 from 사내망주소 로 고른 길을 확인한다"]', NULL, '표를 먼저 채우고(비어 있으면 규칙이 main 으로 넘어가 효과가 없다), 규칙을 넣고, 출발지를 준 ip route get 으로 확인한 뒤, 영구 설정에 적습니다. ip 명령으로 넣은 경로와 규칙은 재부팅하면 사라집니다.', '[2, 0, 3, 1]', NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 843 AND order_index = 8);
