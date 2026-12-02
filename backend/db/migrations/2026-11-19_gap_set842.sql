-- 세트 842. 여러 번 실행해도 안전하다 (NOT EXISTS 가드). 원본: scripts/content-gen 의 세트 정의(502~504 는 gen_pilot_sets.py, 그 밖은 new_sets/set842.py). 새 설치는 02_content_snapshot.sql. docs/specs/spec_pilot_gap_sets.md
INSERT INTO quest_set (id, title, description, sandbox_type, category)
SELECT 842, 'tc netem 으로 장애 흉내 내기: 지연 넣고 재기, 손실과 dropped 카운터, 한 목적지만 느리게', '실습 서버의 lo 에 tc 로 지연과 손실을 직접 넣고 ping 으로 잽니다. netem 지연이 왕복에 어떻게 붙는지, change 로 손실을 더할 때 기존 값이 어떻게 되는지, tc -s 의 dropped 카운터, prio 와 u32 필터로 한 목적지만 느리게 만드는 방법을 다룹니다.', 'linux-net', '네트워크'
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest_set WHERE id = 842);
UPDATE quest_set SET display_order = 862, unit_id = (SELECT id FROM unit WHERE id = 68), icon = '🐢' WHERE id = 842;
ALTER TABLE quest_set ADD COLUMN IF NOT EXISTS is_advanced BOOLEAN NOT NULL DEFAULT FALSE;
UPDATE quest_set SET is_advanced = TRUE WHERE id = 842;
ALTER TABLE quest_set ADD COLUMN IF NOT EXISTS use_case VARCHAR(255) NULL;
UPDATE quest_set SET use_case = '느린 회선·손실을 일부러 만들어 앱의 타임아웃과 재시도를 시험하거나, 누가 남긴 지연 설정을 찾아 지울 때 써요.' WHERE id = 842;

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 842, 1, 'lo 에 지연 넣고 RTT 재기', '`lo` 장치의 기본 qdisc 를 **`netem` 지연 100ms** 로 바꾸세요. 그다음 `ping -c 3 -i 0.2 127.0.0.1` 로 재서 **평균 RTT(ms, 숫자만)** 를 `/tmp/rtt.txt` 에 저장하세요. 100ms 를 넣었는데 평균이 얼마로 나오는지 보세요.', '`tc qdisc add dev lo root netem delay 100ms` 입니다. ping 의 마지막 줄 `rtt min/avg/max/mdev = a/b/c/d ms` 에서 `/` 로 나눈 다섯 번째 값이 평균입니다.', 'tc qdisc add dev lo root netem delay 100ms
tc qdisc show dev lo
ping -c 3 -i 0.2 127.0.0.1 | tail -1 | awk -F/ ''{print $5}'' > /tmp/rtt.txt
cat /tmp/rtt.txt

# 약 200ms. netem 은 장치에서 나가는 패킷에 지연을 붙이는데, lo 는 요청과 응답이 모두 lo 로 나가므로 두 번 붙는다. 실제 서버의 eth0 에 걸면 나가는 쪽에만 붙는다', '["sh", "-c", "ip link set lo up; ip addr add 10.50.0.1/32 dev lo 2>/dev/null"]', '["sh", "-c", "( tc qdisc show dev lo | grep -q ''netem.*delay 100ms'' ) && ( awk ''NR==1 { v = $1 + 0 } END { exit !(NR == 1 && v >= 180 && v < 400) }'' /tmp/rtt.txt )"]', 'terminal', NULL, NULL, NULL, NULL, NULL, '[{"label": "lo 에 netem 지연 100ms 가 걸려 있다", "cmd": ["sh", "-c", "tc qdisc show dev lo | grep -q ''netem.*delay 100ms''"]}, {"label": "저장한 평균이 왕복 지연을 보여 준다", "cmd": ["sh", "-c", "awk ''NR==1 { v = $1 + 0 } END { exit !(NR == 1 && v >= 180 && v < 400) }'' /tmp/rtt.txt"]}]', '[{"title": "tc-netem(8)", "url": "https://man7.org/linux/man-pages/man8/tc-netem.8.html"}, {"title": "tc(8)", "url": "https://man7.org/linux/man-pages/man8/tc.8.html"}]'
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 842 AND order_index = 1);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 842, 2, '손실 더하기와 dropped 카운터', '`lo` 에 이미 `netem delay 50ms` 가 걸려 있습니다. 같은 qdisc 를 **바꿔서(change)** **손실 20%** 를 더하되, **지연 50ms 는 그대로** 두세요. 그다음 `ping -c 20 -i 0.2 -W 1 127.0.0.1` 을 보내고, `tc -s qdisc show dev lo` 에 보이는 **`dropped` 값**을 `/tmp/dropped.txt` 에 숫자만 저장하세요.', '`tc qdisc change dev lo root netem ...` 은 적은 값으로 통째로 바꿉니다. `loss 20%` 만 적으면 지연이 사라집니다. 통계는 `-s` 를 붙여 봅니다.', 'tc qdisc change dev lo root netem delay 50ms loss 20%
tc qdisc show dev lo
ping -c 20 -i 0.2 -W 1 127.0.0.1 | tail -2
tc -s qdisc show dev lo
tc -s qdisc show dev lo | sed -n ''s/.*dropped \\([0-9]*\\).*/\\1/p'' | head -1 > /tmp/dropped.txt
cat /tmp/dropped.txt

# change 는 netem 설정 전체를 새로 적는다. 손실만 적으면 delay 가 0 이 된다. dropped 는 netem 이 버린 패킷 수이고, 요청과 응답이 모두 lo 를 지나므로 ping 의 손실 수와 딱 맞지 않을 수 있다', '["sh", "-c", "ip link set lo up; ip addr add 10.50.0.1/32 dev lo 2>/dev/null; tc qdisc add dev lo root netem delay 50ms"]', '["sh", "-c", "( tc qdisc show dev lo | grep -q ''loss 20%'' ) && ( tc qdisc show dev lo | grep -q ''delay 50ms'' ) && ( d=$(tc -s qdisc show dev lo | sed -n ''s/.*dropped \\\\([0-9]*\\\\).*/\\\\1/p'' | head -1); [ -n \\"$d\\" ] && [ \\"$d\\" -gt 0 ] && [ \\"$(tr -d '' \\\\n'' < /tmp/dropped.txt 2>/dev/null)\\" = \\"$d\\" ] )"]', 'terminal', NULL, NULL, NULL, NULL, NULL, '[{"label": "loss 20% 가 걸려 있다", "cmd": ["sh", "-c", "tc qdisc show dev lo | grep -q ''loss 20%''"]}, {"label": "delay 50ms 도 그대로다", "cmd": ["sh", "-c", "tc qdisc show dev lo | grep -q ''delay 50ms''"]}, {"label": "저장한 값이 지금의 dropped 값이다", "cmd": ["sh", "-c", "d=$(tc -s qdisc show dev lo | sed -n ''s/.*dropped \\\\([0-9]*\\\\).*/\\\\1/p'' | head -1); [ -n \\"$d\\" ] && [ \\"$d\\" -gt 0 ] && [ \\"$(tr -d '' \\\\n'' < /tmp/dropped.txt 2>/dev/null)\\" = \\"$d\\" ]"]}]', '[{"title": "tc-netem(8)", "url": "https://man7.org/linux/man-pages/man8/tc-netem.8.html"}, {"title": "tc(8)", "url": "https://man7.org/linux/man-pages/man8/tc.8.html"}]'
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 842 AND order_index = 2);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 842, 3, '한 목적지로 가는 것만 느리게', '`10.50.0.1`(DB 서버라고 칩시다)로 가는 패킷**만** 200ms 늦추고, `127.0.0.1` 같은 나머지는 그대로 빠르게 두세요. 장치 전체에 netem 을 걸면 모든 트래픽이 느려지니, **`prio` qdisc 를 뿌리에 두고 그 한 칸(band)에만 netem 을 단 뒤, `u32` 필터로 목적지가 `10.50.0.1` 인 패킷을 그 칸으로 보내는** 방법을 쓰세요.', '순서: `tc qdisc add dev lo root handle 1: prio` → `tc qdisc add dev lo parent 1:3 handle 30: netem delay 200ms` → `tc filter add dev lo parent 1:0 protocol ip u32 match ip dst 10.50.0.1/32 flowid 1:3`. prio 의 기본 배분은 보통 트래픽을 1:2 로 보내므로 1:3 은 필터가 보낸 것만 지납니다.', 'tc qdisc add dev lo root handle 1: prio
tc qdisc add dev lo parent 1:3 handle 30: netem delay 200ms
tc filter add dev lo parent 1:0 protocol ip u32 match ip dst 10.50.0.1/32 flowid 1:3
ping -c 2 -i 0.2 10.50.0.1 | tail -1
ping -c 2 -i 0.2 127.0.0.1 | tail -1

# 10.50.0.1 은 약 400ms(요청·응답 모두 목적지가 10.50.0.1 이라 두 번), 127.0.0.1 은 그대로. 운영에서는 특정 의존 서비스만 느려질 때 앱이 어떻게 버티는지 시험할 때 쓴다', '["sh", "-c", "ip link set lo up; ip addr add 10.50.0.1/32 dev lo 2>/dev/null"]', '["sh", "-c", "( ping -c 2 -i 0.2 -W 2 10.50.0.1 | tail -1 | awk -F/ ''{print $5}'' | awk ''{ v = $1 } END { exit !(v != \\"\\" && v + 0 >= 300) }'' ) && ( ping -c 2 -i 0.2 -W 2 127.0.0.1 | tail -1 | awk -F/ ''{print $5}'' | awk ''{ v = $1 } END { exit !(v != \\"\\" && v + 0 < 50) }'' )"]', 'terminal', NULL, NULL, NULL, NULL, NULL, '[{"label": "10.50.0.1 로 가는 ping 은 느리다", "cmd": ["sh", "-c", "ping -c 2 -i 0.2 -W 2 10.50.0.1 | tail -1 | awk -F/ ''{print $5}'' | awk ''{ v = $1 } END { exit !(v != \\"\\" && v + 0 >= 300) }''"]}, {"label": "127.0.0.1 로 가는 ping 은 빠르다", "cmd": ["sh", "-c", "ping -c 2 -i 0.2 -W 2 127.0.0.1 | tail -1 | awk -F/ ''{print $5}'' | awk ''{ v = $1 } END { exit !(v != \\"\\" && v + 0 < 50) }''"]}]', '[{"title": "tc-netem(8)", "url": "https://man7.org/linux/man-pages/man8/tc-netem.8.html"}, {"title": "tc(8)", "url": "https://man7.org/linux/man-pages/man8/tc.8.html"}]'
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 842 AND order_index = 3);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 842, 4, '100ms 를 넣었는데 200ms 가 나온다', '`tc qdisc add dev lo root netem delay 100ms` 를 걸고 `ping 127.0.0.1` 을 했더니 RTT 가 약 200ms 입니다. 가장 알맞은 설명은?', 'netem 은 장치의 어느 방향에 걸리는지 생각해 보세요.', NULL, NULL, '[]', 'choice', '["netem 은 지연 값을 항상 두 배로 적용한다", "ping 은 RTT 를 두 번 더해 보여 준다", "100ms 는 한 방향 값이라 tc 가 자동으로 왕복으로 바꾼다", "netem 은 나가는 패킷에 붙는데, lo 는 요청과 응답이 모두 lo 로 나간다"]', 3, 'qdisc 는 장치에서 **나가는(egress)** 패킷을 다룹니다. lo 에서는 요청도 응답도 lo 로 나가므로 지연이 두 번 붙습니다. 실제 서버의 eth0 에 걸면 나가는 쪽에만 한 번 붙고, 들어오는 쪽에 걸려면 ifb 장치로 돌려서 겁니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 842 AND order_index = 4);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 842, 5, '있든 없든 한 번에 바꾸기', '자동화 스크립트에서 `eth0` 의 netem 을 "없으면 만들고 있으면 바꾸는" 한 줄입니다. 빈칸을 채우세요.', '`add` 는 이미 있으면 실패하고 `change` 는 없으면 실패합니다.', NULL, NULL, '[]', 'fill', '["replace", "add", "change", "show"]', NULL, '`replace` 는 없으면 만들고 있으면 바꿉니다. 시험이 끝나면 `tc qdisc del dev eth0 root` 로 지워 기본 qdisc 로 돌립니다.', '[0]', 'tc qdisc {0} dev eth0 root netem delay 50ms loss 1%', NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 842 AND order_index = 5);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 842, 6, '운영 서버에 지연을 넣어 시험하는 순서', '운영 서버의 `eth0` 에 netem 으로 지연을 넣어 앱의 타임아웃을 시험합니다. 내가 접속을 잃어도 서버가 원래대로 돌아오도록 순서대로 놓으세요.', '되돌릴 준비는 지연을 걸기 전에 합니다.', NULL, NULL, '[]', 'order', '["netem 을 걸고 앱의 응답 시간과 오류를 잰다", "지금의 qdisc 를 `tc qdisc show` 로 기록한다", "시험을 마치고 `tc qdisc del` 로 지운 뒤 RTT 가 돌아왔는지 본다", "몇 분 뒤 netem 을 지우는 작업을 nohup 으로 예약한다"]', NULL, '먼저 지금 상태를 기록하고, 큰 지연·손실 때문에 ssh 가 끊겨도 풀리도록 지우는 작업을 예약합니다(`nohup sh -c "sleep 300; tc qdisc del dev eth0 root" &`). 그다음 걸고 재고, 끝나면 직접 지운 뒤 원래 RTT 로 돌아왔는지 확인합니다.', '[1, 3, 0, 2]', NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 842 AND order_index = 6);
