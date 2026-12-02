-- 세트 841. 여러 번 실행해도 안전하다 (NOT EXISTS 가드). 원본: scripts/content-gen 의 세트 정의(502~504 는 gen_pilot_sets.py, 그 밖은 new_sets/set841.py). 새 설치는 02_content_snapshot.sql. docs/specs/spec_pilot_gap_sets.md
INSERT INTO quest_set (id, title, description, sandbox_type, category)
SELECT 841, 'NAT 직접 다루기: 포트 리다이렉트, 옮긴 서버로 DNAT, conntrack 으로 실제 목적지, nat 카운터', '실습 서버에 nat 규칙을 직접 넣고 접속 결과로 확인합니다. 80 으로 온 요청을 8080 으로 돌리는 REDIRECT, 주소를 옮긴 DB 로 보내는 DNAT, conntrack 표에서 번역된 실제 목적지 찾기, nat 표의 카운터가 패킷이 아니라 연결을 센다는 점을 다룹니다.', 'linux-net', '네트워크'
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest_set WHERE id = 841);
UPDATE quest_set SET display_order = 861, unit_id = (SELECT id FROM unit WHERE id = 85), icon = '🔀' WHERE id = 841;
ALTER TABLE quest_set ADD COLUMN IF NOT EXISTS is_advanced BOOLEAN NOT NULL DEFAULT FALSE;
UPDATE quest_set SET is_advanced = TRUE WHERE id = 841;
ALTER TABLE quest_set ADD COLUMN IF NOT EXISTS use_case VARCHAR(255) NULL;
UPDATE quest_set SET use_case = '서버를 옮겼는데 앱 설정을 바로 못 바꿀 때 주소를 돌려 주거나, NAT 뒤에서 연결이 어디로 가는지 확인할 때 써요.' WHERE id = 841;

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 841, 1, '80 으로 온 요청을 8080 으로 돌리기', '새 웹 서버가 `8080` 에서만 뜹니다(모든 주소에서 받음). 그런데 사람들은 여전히 `10.50.0.1:80` 으로 접속합니다. 서버 설정을 바꾸지 않고, **`10.50.0.1` 의 80 으로 오는 TCP 를 이 서버의 8080 으로 돌리는** nat 규칙을 넣으세요. `nc -w 2 10.50.0.1 80` 으로 확인하면 `new-web` 이 답해야 합니다.

이 실습은 **이 서버 안에서 나가는 연결**을 바꾸므로 `nat` 표의 **`OUTPUT`** 체인에 겁니다. 바깥에서 들어오는 연결을 돌릴 때는 `PREROUTING` 에 겁니다.', '`-j REDIRECT --to-ports 8080` 은 목적지를 이 서버 자신의 8080 으로 바꿉니다. `iptables -t nat -A OUTPUT -d 주소 -p tcp --dport 80 ...` 형태입니다.', 'iptables -t nat -A OUTPUT -d 10.50.0.1 -p tcp --dport 80 -j REDIRECT --to-ports 8080
nc -w 2 10.50.0.1 80 </dev/null
iptables -t nat -L OUTPUT -n -v

# REDIRECT 는 DNAT 의 특수한 경우로, 목적지 주소를 이 서버 자신으로 바꾼다. 바깥 손님의 80 을 돌릴 때는 같은 규칙을 PREROUTING 에 건다', '["sh", "-c", "ip link set lo up; for a in 10.50.0.1 10.50.0.2 10.50.0.3 10.50.0.9; do ip addr add $a/32 dev lo 2>/dev/null; done; nohup perl -MIO::Socket::INET -e ''$s=IO::Socket::INET->new(Listen=>50,LocalAddr=>\\"0.0.0.0\\",LocalPort=>8080,ReuseAddr=>1) or die; while($c=$s->accept){print $c \\"new-web\\\\n\\"; close $c}'' >/dev/null 2>&1 & sleep 0.5"]', '["sh", "-c", "( [ \\"$(timeout 4 nc -w 2 10.50.0.1 80 </dev/null)\\" = new-web ] )"]', 'terminal', NULL, NULL, NULL, NULL, NULL, '[{"label": "10.50.0.1:80 에 붙으면 새 웹 서버가 답한다", "cmd": ["sh", "-c", "[ \\"$(timeout 4 nc -w 2 10.50.0.1 80 </dev/null)\\" = new-web ]"]}]', '[{"title": "iptables-extensions(8): DNAT·REDIRECT", "url": "https://man7.org/linux/man-pages/man8/iptables-extensions.8.html"}, {"title": "conntrack(8)", "url": "https://man7.org/linux/man-pages/man8/conntrack.8.html"}]'
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 841 AND order_index = 1);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 841, 2, '주소를 옮긴 DB 로 보내기 (DNAT)', '앱은 DB 주소가 `10.50.0.2:5432` 로 박혀 있습니다. 그런데 DB 앞단이 `10.50.0.3:6432` 로 옮겨 갔고, 앱 설정은 다음 배포 때나 바꿀 수 있습니다. 그때까지 **`10.50.0.2:5432` 로 가는 연결을 `10.50.0.3:6432` 로 보내는** nat 규칙을 넣으세요. 옮긴 서버는 접속하면 `pgbouncer` 라고 답합니다.

이 실습은 **이 서버 안에서 나가는 연결**을 바꾸므로 `nat` 표의 **`OUTPUT`** 체인에 겁니다. 바깥에서 들어오는 연결을 돌릴 때는 `PREROUTING` 에 겁니다.', '`-j DNAT --to-destination 주소:포트` 입니다. 규칙은 `-d 10.50.0.2 -p tcp --dport 5432` 로 좁힙니다.', 'iptables -t nat -A OUTPUT -d 10.50.0.2 -p tcp --dport 5432 -j DNAT --to-destination 10.50.0.3:6432
nc -w 2 10.50.0.2 5432 </dev/null

# DNAT 는 연결의 첫 패킷에서 목적지를 바꾸고, 같은 연결의 나머지 패킷과 응답은 conntrack 이 기억한 대로 자동으로 바꾼다', '["sh", "-c", "ip link set lo up; for a in 10.50.0.1 10.50.0.2 10.50.0.3 10.50.0.9; do ip addr add $a/32 dev lo 2>/dev/null; done; nohup perl -MIO::Socket::INET -e ''$s=IO::Socket::INET->new(Listen=>50,LocalAddr=>\\"10.50.0.3\\",LocalPort=>6432,ReuseAddr=>1) or die; while($c=$s->accept){print $c \\"pgbouncer\\\\n\\"; close $c}'' >/dev/null 2>&1 & sleep 0.5"]', '["sh", "-c", "( [ \\"$(timeout 4 nc -w 2 10.50.0.2 5432 </dev/null)\\" = pgbouncer ] )"]', 'terminal', NULL, NULL, NULL, NULL, NULL, '[{"label": "10.50.0.2:5432 로 붙으면 옮긴 서버가 답한다", "cmd": ["sh", "-c", "[ \\"$(timeout 4 nc -w 2 10.50.0.2 5432 </dev/null)\\" = pgbouncer ]"]}]', '[{"title": "iptables-extensions(8): DNAT·REDIRECT", "url": "https://man7.org/linux/man-pages/man8/iptables-extensions.8.html"}, {"title": "conntrack(8)", "url": "https://man7.org/linux/man-pages/man8/conntrack.8.html"}]'
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 841 AND order_index = 2);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 841, 3, 'conntrack 으로 번역된 실제 목적지 찾기', '앞 문제의 DNAT 규칙이 이미 걸려 있고, 앱이 `10.50.0.2:5432` 로 맺은 연결 하나가 지금 열려 있습니다. `ss` 로는 앱이 `10.50.0.2:5432` 에 붙은 것으로만 보입니다. **연결 추적 표(conntrack)** 에서 이 연결을 찾아, 실제로 응답하는 쪽의 **주소:포트** 를 `/tmp/real.txt` 에 저장하세요. (예: `10.0.0.1:1234` 형식, 한 줄)', '`conntrack -L -p tcp --orig-dst 10.50.0.2` 의 한 줄에는 원래 방향(`src= dst= sport= dport=`)과 응답 방향이 차례로 나옵니다. 응답 방향의 `src`·`sport` 가 실제 상대입니다. 열려 있는 연결은 `ESTABLISHED` 입니다.', 'conntrack -L -p tcp --orig-dst 10.50.0.2 --state ESTABLISHED
echo 10.50.0.3:6432 > /tmp/real.txt

# 한 줄에 원래 방향(dst=10.50.0.2 dport=5432)과 응답 방향(src=10.50.0.3 sport=6432)이 함께 있다. NAT 뒤의 연결이 실제로 어디로 갔는지는 ss 가 아니라 conntrack 에서 본다', '["sh", "-c", "ip link set lo up; for a in 10.50.0.1 10.50.0.2 10.50.0.3 10.50.0.9; do ip addr add $a/32 dev lo 2>/dev/null; done; nohup perl -MIO::Socket::INET -e ''$s=IO::Socket::INET->new(Listen=>50,LocalAddr=>\\"10.50.0.3\\",LocalPort=>6432,ReuseAddr=>1) or die; while($c=$s->accept){push @k,$c}'' >/dev/null 2>&1 & sleep 0.5; iptables -t nat -A OUTPUT -d 10.50.0.2 -p tcp --dport 5432 -j DNAT --to-destination 10.50.0.3:6432; nohup sh -c ''sleep 600 | nc 10.50.0.2 5432'' >/dev/null 2>&1 & sleep 1"]', '["sh", "-c", "( [ \\"$(tr -d '' \\\\n'' < /tmp/real.txt 2>/dev/null)\\" = 10.50.0.3:6432 ] )"]', 'terminal', NULL, NULL, NULL, NULL, NULL, '[{"label": "저장한 주소:포트가 맞다", "cmd": ["sh", "-c", "[ \\"$(tr -d '' \\\\n'' < /tmp/real.txt 2>/dev/null)\\" = 10.50.0.3:6432 ]"]}]', '[{"title": "iptables-extensions(8): DNAT·REDIRECT", "url": "https://man7.org/linux/man-pages/man8/iptables-extensions.8.html"}, {"title": "conntrack(8)", "url": "https://man7.org/linux/man-pages/man8/conntrack.8.html"}]'
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 841 AND order_index = 3);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 841, 4, 'nat 카운터는 무엇을 셀까', '앞의 DNAT 규칙으로 방금 앱이 짧은 연결 몇 번을 맺었다가 끊었습니다. `iptables -t nat -L OUTPUT -n -v` 로 DNAT 규칙의 **`pkts` 값**을 읽어 `/tmp/pkts.txt` 에 숫자만 저장하세요. 그리고 연결 하나가 패킷을 여러 개 주고받았는데도 이 값이 왜 이만큼인지 생각해 보세요.', '`pkts` 열이 맨 앞에 있습니다. 규칙이 하나뿐이니 그 줄의 첫 값입니다.', 'iptables -t nat -L OUTPUT -n -v
iptables -t nat -L OUTPUT -n -v | awk ''/DNAT/ {print $1}'' > /tmp/pkts.txt
cat /tmp/pkts.txt

# nat 표는 연결의 첫 패킷만 본다(나머지는 conntrack 이 기억한 번역을 쓴다). 그래서 nat 카운터는 사실상 연결 수다. 패킷 수를 보려면 filter 표나 conntrack 의 카운터를 본다', '["sh", "-c", "ip link set lo up; for a in 10.50.0.1 10.50.0.2 10.50.0.3 10.50.0.9; do ip addr add $a/32 dev lo 2>/dev/null; done; nohup perl -MIO::Socket::INET -e ''$s=IO::Socket::INET->new(Listen=>50,LocalAddr=>\\"10.50.0.3\\",LocalPort=>6432,ReuseAddr=>1) or die; while($c=$s->accept){print $c \\"pgbouncer\\\\n\\"; close $c}'' >/dev/null 2>&1 & sleep 0.5; iptables -t nat -A OUTPUT -d 10.50.0.2 -p tcp --dport 5432 -j DNAT --to-destination 10.50.0.3:6432; for i in 1 2 3 4 5; do timeout 4 nc -w 2 10.50.0.2 5432 </dev/null >/dev/null; done"]', '["sh", "-c", "( [ \\"$(tr -d '' \\\\n'' < /tmp/pkts.txt 2>/dev/null)\\" = 5 ] )"]', 'terminal', NULL, NULL, NULL, NULL, NULL, '[{"label": "저장한 값이 맞다", "cmd": ["sh", "-c", "[ \\"$(tr -d '' \\\\n'' < /tmp/pkts.txt 2>/dev/null)\\" = 5 ]"]}]', '[{"title": "iptables-extensions(8): DNAT·REDIRECT", "url": "https://man7.org/linux/man-pages/man8/iptables-extensions.8.html"}, {"title": "conntrack(8)", "url": "https://man7.org/linux/man-pages/man8/conntrack.8.html"}]'
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 841 AND order_index = 4);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 841, 5, '들어오는 포트포워딩은 어느 체인에', '바깥에서 이 서버의 `203.0.113.10:443` 으로 들어오는 연결을 안쪽 서버 `10.0.0.5:8443` 으로 보내려고 합니다. DNAT 규칙을 걸 곳으로 알맞은 것은?', '목적지를 바꾸는 일은 경로를 정하기 전에 해야 합니다.', NULL, NULL, '[]', 'choice', '["nat 표의 POSTROUTING", "nat 표의 PREROUTING", "filter 표의 INPUT", "nat 표의 OUTPUT"]', 1, '들어온 패킷은 PREROUTING 을 지난 뒤 경로가 정해지므로, 목적지를 바꾸는 DNAT 는 PREROUTING 에 겁니다. 이 서버 자신이 만든 연결은 PREROUTING 을 지나지 않아 OUTPUT 에 겁니다(이 세트의 실습). 출발지를 바꾸는 SNAT·MASQUERADE 는 POSTROUTING 입니다. 그리고 패킷을 넘겨 주려면 net.ipv4.ip_forward=1 과 FORWARD 허용이 함께 필요합니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 841 AND order_index = 5);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 841, 6, 'MASQUERADE 와 SNAT', '사무실 공유기처럼 안쪽 사설망이 바깥 인터페이스 하나로 나가게 하려고 합니다. 바깥 인터페이스 주소가 DHCP 로 자주 바뀝니다. 알맞은 것은?', '바뀌는 주소를 규칙에 박아 둘 수 있는지 생각해 보세요.', NULL, NULL, '[]', 'choice', '["MASQUERADE: 나가는 인터페이스의 지금 주소를 그때그때 쓴다", "SNAT --to-source: 주소가 바뀌어도 자동으로 따라간다", "DNAT: 출발지를 바깥 주소로 바꾼다", "REDIRECT: 출발지를 이 서버 주소로 바꾼다"]', 0, 'MASQUERADE 는 패킷이 나갈 때 그 인터페이스의 현재 주소로 출발지를 바꿉니다. 주소가 고정이면 SNAT --to-source 가 조금 더 가볍습니다. DNAT·REDIRECT 는 목적지를 바꿉니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 841 AND order_index = 6);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 841, 7, '안쪽 망을 바깥으로 내보내기', '`10.0.0.0/24` 에서 `eth0` 으로 나가는 연결의 출발지를 `eth0` 의 주소로 바꾸는 규칙입니다. 빈칸을 채우세요.', '출발지를 바꾸는 체인과, 주소가 바뀌어도 따라가는 타깃입니다.', NULL, NULL, '[]', 'fill', '["POSTROUTING", "PREROUTING", "MASQUERADE", "DNAT"]', NULL, '출발지 변환은 경로가 정해진 뒤 나가기 직전인 POSTROUTING 에서 합니다. MASQUERADE 는 나가는 인터페이스의 주소를 씁니다.', '[0, 2]', 'iptables -t nat -A {0} -s 10.0.0.0/24 -o eth0 -j {1}', NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 841 AND order_index = 7);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 841, 8, '포트포워딩이 안 될 때 확인 순서', '바깥 → 이 서버 443 → 안쪽 서버 8443 포트포워딩을 걸었는데 접속이 안 됩니다. 패킷이 지나는 순서대로 확인하도록 놓으세요.', '패킷이 들어와서 번역되고, 넘겨지고, 안쪽 서버가 응답해 돌아오는 순서입니다.', NULL, NULL, '[]', 'order', '["FORWARD 체인이 그 연결을 허용하는지 본다", "PREROUTING 의 DNAT 규칙 카운터가 오르는지 본다", "안쪽 서버의 응답이 이 서버를 거쳐 돌아오는지(안쪽 서버의 기본 경로) 본다", "net.ipv4.ip_forward 가 1 인지 본다"]', NULL, '먼저 DNAT 규칙이 맞는지(카운터가 오르는지) 보고, 패킷을 넘겨 줄 수 있는지(ip_forward), 넘길 때 막히지 않는지(FORWARD)를 봅니다. 마지막으로 안쪽 서버의 응답이 같은 길로 돌아오는지 봅니다. 안쪽 서버의 기본 경로가 다른 곳을 가리키면 응답이 엉뚱한 길로 나가 연결이 맺어지지 않습니다.', '[1, 3, 0, 2]', NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 841 AND order_index = 8);
