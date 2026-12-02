-- 세트 844. 여러 번 실행해도 안전하다 (NOT EXISTS 가드). 원본: scripts/content-gen 의 세트 정의(502~504 는 gen_pilot_sets.py, 그 밖은 new_sets/set844.py). 새 설치는 02_content_snapshot.sql. docs/specs/spec_pilot_gap_sets.md
INSERT INTO quest_set (id, title, description, sandbox_type, category)
SELECT 844, '연결 장애 상황집(5) 직접 고치기: 응답이 막힌 방화벽, 포트포워딩 오타, 남은 지연, 막힌 정책 라우팅, 숨은 nft 규칙', '고장 난 실습 서버를 받아 원인을 찾아 직접 고칩니다. 허용했는데 아무 접속도 안 되는 방화벽, 엉뚱한 곳으로 보내는 포트포워딩, 누가 남긴 tc 지연, 사내망 출발만 No route to host 가 나는 정책 라우팅, iptables 에는 안 보이는데 접속을 막는 nft 표를 다룹니다. 채점은 고친 뒤의 실제 접속과 경로로 합니다.', 'linux-net', '네트워크'
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest_set WHERE id = 844);
UPDATE quest_set SET display_order = 864, unit_id = (SELECT id FROM unit WHERE id = 43), icon = '🛠️' WHERE id = 844;
ALTER TABLE quest_set ADD COLUMN IF NOT EXISTS is_advanced BOOLEAN NOT NULL DEFAULT FALSE;
UPDATE quest_set SET is_advanced = TRUE WHERE id = 844;
ALTER TABLE quest_set ADD COLUMN IF NOT EXISTS use_case VARCHAR(255) NULL;
UPDATE quest_set SET use_case = '"설정은 맞는데 안 돼요" 라는 장애를 받았을 때 방화벽·NAT·tc·경로를 차례로 의심하고 고치는 순서를 몸에 익혀요.' WHERE id = 844;

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 844, 1, '허용했는데 아무 접속도 안 된다', '서비스 주소는 `10.50.0.1`, 손님 주소는 `10.50.0.9` 입니다(같은 서버의 lo 에 붙어 있음). 접속 확인은 `nc -zv -w 2 -s 10.50.0.9 10.50.0.1 포트`.

"웹(80)이 안 열린다"는 신고입니다. 방화벽 담당자는 "22 와 80 은 허용했다"고 합니다. 원인을 찾아 고치세요. 22·80 은 열리고 **3306 은 계속 막혀** 있어야 하며, 기본 정책 DROP 은 유지합니다.', '`iptables -L INPUT -n -v --line-numbers` 로 카운터를 보세요. 80 허용 규칙의 카운터는 오르는데 연결이 안 된다면, 돌아오는 응답이 어디서 막히는지 생각해 보세요.', 'iptables -L INPUT -n -v --line-numbers
nc -zv -w 2 -s 10.50.0.9 10.50.0.1 80     # timed out
iptables -I INPUT 1 -m conntrack --ctstate ESTABLISHED,RELATED -j ACCEPT
nc -zv -w 2 -s 10.50.0.9 10.50.0.1 80

# 80 규칙 카운터는 SYN 으로 오르지만, 서버의 SYN-ACK 응답이 INPUT 의 기본 정책 DROP 에 버려진다. ESTABLISHED 규칙을 맨 앞에 넣으면 응답이 들어온다', '["sh", "-c", "ip link set lo up; for a in 10.50.0.1 10.50.0.2 10.50.0.3 10.50.0.9; do ip addr add $a/32 dev lo 2>/dev/null; done; nohup perl -MIO::Socket::INET -e ''$s=IO::Socket::INET->new(Listen=>50,LocalAddr=>\\"10.50.0.1\\",LocalPort=>22,ReuseAddr=>1) or die; while($c=$s->accept){print $c \\"ssh\\\\n\\"; close $c}'' >/dev/null 2>&1 & nohup perl -MIO::Socket::INET -e ''$s=IO::Socket::INET->new(Listen=>50,LocalAddr=>\\"10.50.0.1\\",LocalPort=>80,ReuseAddr=>1) or die; while($c=$s->accept){print $c \\"web\\\\n\\"; close $c}'' >/dev/null 2>&1 & nohup perl -MIO::Socket::INET -e ''$s=IO::Socket::INET->new(Listen=>50,LocalAddr=>\\"10.50.0.1\\",LocalPort=>3306,ReuseAddr=>1) or die; while($c=$s->accept){print $c \\"db\\\\n\\"; close $c}'' >/dev/null 2>&1 & sleep 0.5; iptables -A INPUT -d 10.50.0.1 -p tcp --dport 22 -j ACCEPT; iptables -A INPUT -d 10.50.0.1 -p tcp --dport 80 -j ACCEPT; iptables -P INPUT DROP"]', '["sh", "-c", "( timeout 4 nc -z -w 2 -s 10.50.0.9 10.50.0.1 80 ) && ( timeout 4 nc -z -w 2 -s 10.50.0.9 10.50.0.1 22 ) && ( ! timeout 4 nc -z -w 2 -s 10.50.0.9 10.50.0.1 3306 ) && ( iptables -S INPUT | grep -qx -- ''-P INPUT DROP'' )"]', 'terminal', NULL, NULL, NULL, NULL, NULL, '[{"label": "80 에 접속된다", "cmd": ["sh", "-c", "timeout 4 nc -z -w 2 -s 10.50.0.9 10.50.0.1 80"]}, {"label": "22 에 접속된다", "cmd": ["sh", "-c", "timeout 4 nc -z -w 2 -s 10.50.0.9 10.50.0.1 22"]}, {"label": "3306 은 막혀 있다", "cmd": ["sh", "-c", "! timeout 4 nc -z -w 2 -s 10.50.0.9 10.50.0.1 3306"]}, {"label": "기본 정책 DROP 은 그대로다", "cmd": ["sh", "-c", "iptables -S INPUT | grep -qx -- ''-P INPUT DROP''"]}]', '[{"title": "iptables(8)", "url": "https://man7.org/linux/man-pages/man8/iptables.8.html"}, {"title": "nft(8)", "url": "https://man7.org/linux/man-pages/man8/nft.8.html"}]'
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 844 AND order_index = 1);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 844, 2, 'DB 앞단으로 보내는 포트포워딩이 엉뚱하다', '서비스 주소는 `10.50.0.1`, 손님 주소는 `10.50.0.9` 입니다(같은 서버의 lo 에 붙어 있음). 접속 확인은 `nc -zv -w 2 -s 10.50.0.9 10.50.0.1 포트`.

앱은 `10.50.0.2:5432` 로 붙고, nat 규칙이 그 연결을 새 DB 앞단으로 보내도록 되어 있습니다. 새 앞단은 **`10.50.0.3` 에서 실제로 떠 있는 포트**입니다. 그런데 앱 접속이 거절됩니다. 원인을 찾아 고치세요. 고친 뒤 `nc -w 2 10.50.0.2 5432` 에 `pgbouncer` 가 답해야 합니다.', '`iptables -t nat -S OUTPUT` 로 규칙이 보내는 곳을 보고, `ss -ltn` 으로 10.50.0.3 에서 실제로 듣는 포트와 비교하세요. 규칙을 고칠 때는 `-R` 로 바꾸거나 지우고 다시 넣습니다(틀린 규칙 뒤에 맞는 규칙을 덧붙이면 앞의 것이 먼저 맞습니다).', 'iptables -t nat -S OUTPUT
ss -ltn | grep 10.50.0.3
iptables -t nat -R OUTPUT 1 -d 10.50.0.2 -p tcp --dport 5432 -j DNAT --to-destination 10.50.0.3:6432
nc -w 2 10.50.0.2 5432 </dev/null

# 6543 과 6432 처럼 숫자를 뒤바꾼 오타가 흔하다. DNAT 대상 포트에서 듣는 프로그램이 없으면 앱은 refused 를 받는다', '["sh", "-c", "ip link set lo up; for a in 10.50.0.1 10.50.0.2 10.50.0.3 10.50.0.9; do ip addr add $a/32 dev lo 2>/dev/null; done; nohup perl -MIO::Socket::INET -e ''$s=IO::Socket::INET->new(Listen=>50,LocalAddr=>\\"10.50.0.3\\",LocalPort=>6432,ReuseAddr=>1) or die; while($c=$s->accept){print $c \\"pgbouncer\\\\n\\"; close $c}'' >/dev/null 2>&1 & sleep 0.5; iptables -t nat -A OUTPUT -d 10.50.0.2 -p tcp --dport 5432 -j DNAT --to-destination 10.50.0.3:6543"]', '["sh", "-c", "( [ \\"$(timeout 4 nc -w 2 10.50.0.2 5432 </dev/null)\\" = pgbouncer ] )"]', 'terminal', NULL, NULL, NULL, NULL, NULL, '[{"label": "10.50.0.2:5432 로 붙으면 새 앞단이 답한다", "cmd": ["sh", "-c", "[ \\"$(timeout 4 nc -w 2 10.50.0.2 5432 </dev/null)\\" = pgbouncer ]"]}]', '[{"title": "iptables(8)", "url": "https://man7.org/linux/man-pages/man8/iptables.8.html"}, {"title": "nft(8)", "url": "https://man7.org/linux/man-pages/man8/nft.8.html"}]'
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 844 AND order_index = 2);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 844, 3, '모든 요청이 0.5초씩 느리다', '서비스 주소는 `10.50.0.1`, 손님 주소는 `10.50.0.9` 입니다(같은 서버의 lo 에 붙어 있음). 접속 확인은 `nc -zv -w 2 -s 10.50.0.9 10.50.0.1 포트`.

앱도 DB 도 멀쩡한데 이 서버에서 나가는 모든 요청이 0.5초씩 느리다는 신고입니다. CPU·메모리는 한가합니다. 어제 이 서버에서 누군가 장애 흉내 시험을 했다고 합니다. 원인을 찾아 없애세요.', '`ping -c 3 10.50.0.1` 로 RTT 를 보고, 장치에 걸린 qdisc 를 `tc qdisc show` 로 보세요.', 'ping -c 3 -i 0.2 10.50.0.1 | tail -1
tc qdisc show dev lo
tc qdisc del dev lo root
ping -c 3 -i 0.2 10.50.0.1 | tail -1

# 시험용 netem 이 lo 에 남아 있었다. tc 설정은 재부팅 전까지 남으므로, 시험이 끝나면 지우고 확인하는 것까지가 시험이다', '["sh", "-c", "ip link set lo up; for a in 10.50.0.1 10.50.0.2 10.50.0.3 10.50.0.9; do ip addr add $a/32 dev lo 2>/dev/null; done; tc qdisc add dev lo root netem delay 250ms"]', '["sh", "-c", "( ! tc qdisc show dev lo | grep -q netem ) && ( ping -c 2 -i 0.2 -W 2 10.50.0.1 | tail -1 | awk -F/ ''{ v = $5 } END { exit !(v != \\"\\" && v + 0 < 50) }'' )"]', 'terminal', NULL, NULL, NULL, NULL, NULL, '[{"label": "netem 이 남아 있지 않다", "cmd": ["sh", "-c", "! tc qdisc show dev lo | grep -q netem"]}, {"label": "ping 이 다시 빠르다", "cmd": ["sh", "-c", "ping -c 2 -i 0.2 -W 2 10.50.0.1 | tail -1 | awk -F/ ''{ v = $5 } END { exit !(v != \\"\\" && v + 0 < 50) }''"]}]', '[{"title": "iptables(8)", "url": "https://man7.org/linux/man-pages/man8/iptables.8.html"}, {"title": "nft(8)", "url": "https://man7.org/linux/man-pages/man8/nft.8.html"}]'
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 844 AND order_index = 3);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 844, 4, '사내망에서 나가는 것만 No route to host', '서비스 주소는 `10.50.0.1`, 손님 주소는 `10.50.0.9` 입니다(같은 서버의 lo 에 붙어 있음). 접속 확인은 `nc -zv -w 2 -s 10.50.0.9 10.50.0.1 포트`.

이 서버는 사내망(`lan0`, 10.60.0.0/24)의 출구입니다. 사내망에서 출발한 트래픽은 계약상 `wan2`(라우터 198.51.100.254)로 나가도록 정책 라우팅이 걸려 있습니다. 그런데 어제 회선 점검 뒤로 **사내망 출발 트래픽만** `No route to host` 가 납니다(이 서버 자신의 트래픽은 wan1 으로 잘 나갑니다). 원인을 찾아, **규칙은 그대로 두고** 사내망 출발 트래픽이 다시 `wan2` 로 나가게 고치세요.', '`ip rule` 로 사내망 출발이 어느 표를 보는지 찾고, `ip route show table 그번호` 로 그 표를 보세요. `ip route get 8.8.8.8 from 10.60.0.1` 로 확인합니다. 같은 대역의 경로를 바꿀 때는 `ip route replace` 를 씁니다.', 'ip route get 8.8.8.8 from 10.60.0.1     # No route to host
ip rule
ip route show table 100                 # unreachable default
ip route replace default via 198.51.100.254 table 100
ip route get 8.8.8.8 from 10.60.0.1

# 점검 때 막아 둔 unreachable 경로가 표 100 에 남아 있었다. 표가 비어 있으면 main 으로 넘어가지만, unreachable 은 ''여기서 끝''이라 오류가 난다', '["sh", "-c", "ip link set lo up; ip link add wan1 type veth peer name wan1p; ip link add wan2 type veth peer name wan2p; ip link add lan0 type veth peer name lan0p; for d in wan1 wan1p wan2 wan2p lan0 lan0p; do ip link set $d up; done; ip addr add 203.0.113.10/24 dev wan1; ip addr add 198.51.100.10/24 dev wan2; ip addr add 10.60.0.1/24 dev lan0; ip route add default via 203.0.113.254; ip rule add from 10.60.0.0/24 lookup 100; ip route add unreachable default table 100"]', '["sh", "-c", "( ip route get 8.8.8.8 from 10.60.0.1 2>/dev/null | grep -q ''via 198.51.100.254 dev wan2'' ) && ( ip rule | grep -q ''from 10.60.0.0/24 lookup 100'' ) && ( ip route get 8.8.8.8 2>/dev/null | grep -q ''via 203.0.113.254 dev wan1'' )"]', 'terminal', NULL, NULL, NULL, NULL, NULL, '[{"label": "사내망 출발은 wan2 로 나간다", "cmd": ["sh", "-c", "ip route get 8.8.8.8 from 10.60.0.1 2>/dev/null | grep -q ''via 198.51.100.254 dev wan2''"]}, {"label": "정책 규칙은 그대로다", "cmd": ["sh", "-c", "ip rule | grep -q ''from 10.60.0.0/24 lookup 100''"]}, {"label": "이 서버 자신은 wan1 으로 나간다", "cmd": ["sh", "-c", "ip route get 8.8.8.8 2>/dev/null | grep -q ''via 203.0.113.254 dev wan1''"]}]', '[{"title": "iptables(8)", "url": "https://man7.org/linux/man-pages/man8/iptables.8.html"}, {"title": "nft(8)", "url": "https://man7.org/linux/man-pages/man8/nft.8.html"}]'
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 844 AND order_index = 4);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 844, 5, 'iptables 에는 없는데 80 이 막힌다', '서비스 주소는 `10.50.0.1`, 손님 주소는 `10.50.0.9` 입니다(같은 서버의 lo 에 붙어 있음). 접속 확인은 `nc -zv -w 2 -s 10.50.0.9 10.50.0.1 포트`.

80(web)이 막혔다는 신고입니다. 그런데 `iptables -S` 에는 80 을 막는 규칙이 없습니다(DB 3306 을 막는 규칙만 있습니다). 원인을 찾아 **80 을 막는 것만** 없애세요. **3306 차단은 유지**해야 합니다.', 'iptables 말고도 커널 방화벽 규칙을 넣는 도구가 있습니다. `nft list ruleset` 으로 전체를 보세요. `nft flush ruleset` 은 iptables 규칙까지 모두 지웁니다.', 'iptables -S
nft list ruleset
nft delete table inet legacy
nc -zv -w 2 -s 10.50.0.9 10.50.0.1 80

# 예전 도구가 만든 nft 표가 남아 있었다. 이 서버의 iptables 도 nft 위에서 돌아 nft list ruleset 에 table ip filter 로 함께 보인다. 그래서 nft flush ruleset 을 하면 3306 차단까지 사라진다. 표 하나나 규칙 하나(nft -a 로 handle 을 보고 delete rule)만 지운다', '["sh", "-c", "ip link set lo up; for a in 10.50.0.1 10.50.0.2 10.50.0.3 10.50.0.9; do ip addr add $a/32 dev lo 2>/dev/null; done; nohup perl -MIO::Socket::INET -e ''$s=IO::Socket::INET->new(Listen=>50,LocalAddr=>\\"10.50.0.1\\",LocalPort=>80,ReuseAddr=>1) or die; while($c=$s->accept){print $c \\"web\\\\n\\"; close $c}'' >/dev/null 2>&1 & nohup perl -MIO::Socket::INET -e ''$s=IO::Socket::INET->new(Listen=>50,LocalAddr=>\\"10.50.0.1\\",LocalPort=>3306,ReuseAddr=>1) or die; while($c=$s->accept){print $c \\"db\\\\n\\"; close $c}'' >/dev/null 2>&1 & sleep 0.5; iptables -A INPUT -d 10.50.0.1 -p tcp --dport 3306 -j DROP; nft add table inet legacy; nft add chain inet legacy input ''{ type filter hook input priority 0; policy accept; }''; nft add rule inet legacy input ip daddr 10.50.0.1 tcp dport 80 drop"]', '["sh", "-c", "( timeout 4 nc -z -w 2 -s 10.50.0.9 10.50.0.1 80 ) && ( ! timeout 4 nc -z -w 2 -s 10.50.0.9 10.50.0.1 3306 )"]', 'terminal', NULL, NULL, NULL, NULL, NULL, '[{"label": "80 에 접속된다", "cmd": ["sh", "-c", "timeout 4 nc -z -w 2 -s 10.50.0.9 10.50.0.1 80"]}, {"label": "3306 은 여전히 막혀 있다", "cmd": ["sh", "-c", "! timeout 4 nc -z -w 2 -s 10.50.0.9 10.50.0.1 3306"]}]', '[{"title": "iptables(8)", "url": "https://man7.org/linux/man-pages/man8/iptables.8.html"}, {"title": "nft(8)", "url": "https://man7.org/linux/man-pages/man8/nft.8.html"}]'
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 844 AND order_index = 5);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 844, 6, '규칙 카운터는 오르는데 연결이 안 된다', '기본 정책이 DROP 인 서버에서 80 허용 규칙의 카운터는 접속 시도마다 오르는데, 클라이언트는 시간 초과로 실패합니다. 가장 먼저 의심할 것은?', '카운터가 오른다는 것은 첫 패킷(SYN)은 허용됐다는 뜻입니다.', NULL, NULL, '[]', 'choice', '["80 에서 듣는 프로그램이 없다", "DNS 가 잘못된 주소를 준다", "클라이언트의 MTU 가 너무 크다", "이미 맺은 연결의 응답을 받아 주는 ESTABLISHED 규칙이 없다"]', 3, 'SYN 은 허용 규칙에 맞아 카운터가 오르지만, 이어지는 패킷과 응답이 기본 정책에 버려지면 연결이 맺어지지 않습니다. 듣는 프로그램이 없으면 시간 초과가 아니라 곧바로 refused 가 납니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 844 AND order_index = 6);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 844, 7, '"설정은 맞는데 안 돼요" 를 좁히는 순서', '한 서버에서 특정 서비스로의 접속이 안 될 때, 이 세트에서 다룬 원인을 패킷이 겪는 순서에 가깝게 점검하도록 놓으세요.', '먼저 길이 있는지, 그다음 걸러지는지, 그다음 바뀌는지, 마지막으로 늦어지는지입니다.', NULL, NULL, '[]', 'order', '["nat 규칙이 목적지를 엉뚱하게 바꾸는지 본다 (iptables -t nat -S, conntrack -L)", "경로가 있는지 본다 (ip route get 목적지 from 출발지, ip rule)", "tc 로 남은 지연·손실이 있는지 본다 (tc qdisc show)", "방화벽이 막는지 본다 (iptables -L -n -v, nft list ruleset)"]', NULL, '갈 길이 없으면(경로·정책 라우팅) 다른 것은 볼 필요가 없습니다. 길이 있으면 걸러지는지(iptables 와 nft 를 둘 다), 그다음 목적지가 바뀌는지(nat·conntrack), 연결은 되는데 느리면 qdisc 를 봅니다.', '[1, 3, 0, 2]', NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 844 AND order_index = 7);
