-- 세트 981. 여러 번 실행해도 안전하다 (NOT EXISTS 가드). 원본: scripts/content-gen 의 세트 정의(502~504 는 gen_pilot_sets.py, 그 밖은 new_sets/set981.py). 새 설치는 02_content_snapshot.sql. docs/specs/spec_pilot_gap_sets.md
INSERT INTO quest_set (id, title, description, sandbox_type, category)
SELECT 981, 'TCP 는 어떻게 믿을 만하게 보내나: 순서 번호와 ACK, 재전송, 흐름 제어와 혼잡 제어', '잃어버리고 뒤섞이는 네트워크 위에서 TCP 가 데이터를 빠짐없이 순서대로 보내는 원리를 문제로 익힙니다. 누적 ACK, 타임아웃과 중복 ACK 로 시작하는 재전송, 받는 쪽을 지키는 흐름 제어(rwnd)와 네트워크를 지키는 혼잡 제어(cwnd), 느린 시작과 톱니 모양 창, 창과 RTT 로 정해지는 처리량, CUBIC 과 BBR 의 차이를 다룹니다.', 'quiz', '네트워크'
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest_set WHERE id = 981);
UPDATE quest_set SET display_order = 0, unit_id = (SELECT id FROM unit WHERE id = 68), icon = '📦' WHERE id = 981;
ALTER TABLE quest_set ADD COLUMN IF NOT EXISTS use_case VARCHAR(255) NULL;
UPDATE quest_set SET use_case = '"회선은 넓은데 전송이 느리다", "멀리 있는 지사만 느리다", "가끔 몇 초씩 멈춘다" 같은 신고를 손실·지연·창 크기 중 무엇 때문인지 나눠 생각하는 바탕이 돼요.' WHERE id = 981;

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 981, 1, 'ACK 번호가 말하는 것', '받는 쪽이 보낸 ACK 번호가 `5001` 입니다. 이 ACK 가 보내는 쪽에 알려 주는 것은?', 'TCP 는 패킷 개수가 아니라 바이트에 번호를 붙입니다.', NULL, NULL, '[]', 'choice', '["5000번 바이트까지 다 받았고 다음은 5001번을 기다린다", "5001번째 패킷 하나를 방금 무사히 받았다", "앞으로 5001바이트만큼 더 보내도 된다", "5001번 바이트가 손상되어 다시 보내야 한다"]', 0, 'TCP 의 ACK 는 누적 확인입니다. "이 번호 바로 앞까지는 빠짐없이 받았으니 다음은 이 번호부터 보내 달라" 는 뜻입니다. 그래서 중간 하나가 빠지면 그 뒤를 받아도 ACK 번호는 빠진 곳에 머뭅니다. 얼마나 더 보내도 되는지는 ACK 번호가 아니라 함께 오는 창(window) 값이 알려 줍니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 981 AND order_index = 1);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 981, 2, '재전송이 시작되는 두 가지 계기', 'TCP 보내는 쪽이 세그먼트를 다시 보내기로 결정하는 계기 두 가지를 바르게 고른 것은?', '하나는 시간을 재다가, 하나는 같은 ACK 가 거듭 오는 것을 보고 판단합니다.', NULL, NULL, '[]', 'choice', '["받는 쪽의 재전송 요청 패킷, 라우터의 ICMP 알림", "창 크기가 0 이 됨, 연결 종료 요청(FIN)을 받음", "체크섬 오류 알림을 받음, 보낸 지 1초가 지남", "재전송 타이머(RTO) 만료, 같은 ACK 가 세 번 더 옴"]', 3, '확인이 너무 오래 오지 않으면 타이머(RTO)가 끝나 다시 보내고, 같은 ACK 번호가 연달아 세 번 더 오면(중복 ACK) 타이머를 기다리지 않고 바로 다시 보냅니다(빠른 재전송). TCP 에는 따로 "다시 보내 달라" 는 패킷이 없고, 손상된 세그먼트는 받는 쪽이 조용히 버립니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 981 AND order_index = 2);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 981, 3, 'RTO 는 고정값이 아니다', '`ss -ti` 에서 어떤 연결은 `rto:204`, 다른 연결은 `rto:620` 입니다. 재전송 타이머 값이 연결마다 다른 가장 큰 이유는?', '타이머가 너무 짧으면 멀쩡한 것을 다시 보내고, 너무 길면 손실 복구가 늦습니다.', NULL, NULL, '[]', 'choice', '["서버 프로그램이 연결을 맺을 때마다 따로 정해 주기 때문", "먼저 맺은 연결일수록 오래 기다리도록 늘어나기 때문", "연결마다 잰 왕복 시간(RTT)과 그 흔들림으로 계산하기 때문", "받는 쪽 버퍼가 클수록 길게 잡기 때문"]', 2, 'RTO 는 그 연결에서 잰 RTT 평균과 흔들림(편차)으로 계산합니다(리눅스 최솟값 약 200ms). 멀리 있는 상대일수록 길어집니다. 다시 보낸 것도 확인이 안 오면 RTO 를 두 배씩 늘리며(지수 백오프) 기다리는데, 982 실습에서 이것을 직접 봅니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 981 AND order_index = 3);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 981, 4, '흐름 제어와 혼잡 제어', 'TCP 의 흐름 제어와 혼잡 제어를 바르게 구별한 것은?', '각각 누구를 넘치지 않게 지키는지 생각해 보세요.', NULL, NULL, '[]', 'choice', '["흐름 제어는 라우터가, 혼잡 제어는 받는 쪽 앱이 맡는다", "흐름 제어는 받는 쪽 버퍼를, 혼잡 제어는 중간 네트워크를 지킨다", "둘은 같은 기능을 표준마다 다르게 부르는 이름이다", "흐름 제어는 UDP 에, 혼잡 제어는 TCP 에만 있다"]', 1, '흐름 제어는 받는 쪽이 광고하는 창(rwnd, 아직 비어 있는 수신 버퍼)으로 받는 쪽이 넘치지 않게 합니다. 혼잡 제어는 보내는 쪽이 스스로 정하는 혼잡 창(cwnd)으로 중간 경로가 넘치지 않게 합니다. 둘 다 보내는 쪽 TCP 가 지키며, UDP 에는 둘 다 없습니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 981 AND order_index = 4);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 981, 5, '한 번에 확인 없이 보낼 수 있는 양', '보내는 쪽이 ACK 를 기다리지 않고 내보낼 수 있는 데이터 양은 두 창 중 작은 쪽으로 정해집니다. 빈칸을 채우세요.', '하나는 받는 쪽이 알려 주고, 하나는 보내는 쪽이 손실을 보며 스스로 조절합니다.', NULL, NULL, '[]', 'fill', '["min", "max", "sum", "avg"]', NULL, '받는 쪽 버퍼와 네트워크 둘 다 넘치지 않으려면 둘 중 작은 값까지만 보낼 수 있습니다. 그래서 받는 쪽 앱이 느리면 rwnd 가, 경로가 혼잡하면 cwnd 가 전송 속도를 묶습니다.', '[0]', '아직 확인받지 못한 데이터 ≤ {0}( rwnd, cwnd )', NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 981 AND order_index = 5);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 981, 6, '받는 앱이 읽지 않으면', '받는 쪽 프로그램이 멈춰 소켓에서 데이터를 읽지 않습니다. 보내는 쪽은 계속 쓰려고 합니다. 두 쪽의 `ss -tn` 에는 어떻게 보일까요?', '980 에서 본 Recv-Q·Send-Q 의 뜻을 떠올려 보세요. 받은 데이터는 앱이 읽어야 버퍼에서 빠집니다.', NULL, NULL, '[]', 'choice', '["받는 쪽 Send-Q 가 차고, 보내는 쪽 Recv-Q 가 쌓인다", "두 쪽 모두 0 으로 비어 있고 연결이 바로 끊긴다", "받는 쪽은 비어 있고 보내는 쪽만 재전송을 거듭한다", "받는 쪽 Recv-Q 가 차고, 보내는 쪽 Send-Q 도 쌓인다"]', 3, '받는 쪽 앱이 읽지 않으면 수신 버퍼(Recv-Q)가 차고, 광고 창이 0 이 됩니다(zero window). 보내는 쪽은 더 보내지 못해 송신 버퍼(Send-Q)에 데이터가 쌓이고, 앱의 write 는 결국 막힙니다. 손실이 아니므로 재전송이 아니라 가끔 창이 열렸는지 묻는 탐색 패킷만 오갑니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 981 AND order_index = 6);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 981, 7, '느린 시작', '새 연결이 막 데이터를 보내기 시작했습니다. 손실이 없는 동안 "느린 시작(slow start)" 단계에서 혼잡 창(cwnd)은 어떻게 커질까요?', '이름과 달리 빠르게 커집니다. ACK 하나마다 창이 한 세그먼트씩 늘어납니다.', NULL, NULL, '[]', 'choice', '["RTT 마다 한 세그먼트씩 늘어난다", "처음부터 받는 쪽 창 크기로 시작한다", "RTT 마다 대략 두 배씩 커진다", "손실이 날 때까지 그대로 유지된다"]', 2, 'ACK 를 받을 때마다 cwnd 를 한 세그먼트씩 늘리므로, 한 RTT 동안 보낸 만큼 ACK 가 돌아와 RTT 마다 거의 두 배가 됩니다. 작은 값(리눅스 기본 10 세그먼트)에서 시작해 빠르게 키우다가, 임계값(ssthresh)을 넘으면 RTT 마다 한 세그먼트씩 늘리는 혼잡 회피로 바뀝니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 981 AND order_index = 7);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 981, 8, '톱니 모양의 창', '오래 이어지는 전송에서 CUBIC 이나 Reno 같은 손실 기반 알고리즘의 cwnd 를 그려 보면 톱니 모양이 됩니다. 그 이유로 알맞은 것은?', '창을 늘리는 방식과 줄이는 방식이 다릅니다.', NULL, NULL, '[]', 'choice', '["받는 쪽이 일정한 간격으로 창을 0 으로 광고해서", "천천히 늘리다가 손실을 보면 크게 줄이기를 되풀이해서", "라우터가 주기적으로 연결을 끊었다 다시 맺어서", "RTO 타이머가 1초마다 창을 처음 값으로 되돌려서"]', 1, '손실이 없으면 창을 조금씩 키워 쓸 수 있는 대역을 더듬고, 손실(중복 ACK)을 보면 혼잡 신호로 여겨 창을 크게(Reno 는 절반, CUBIC 은 약 70%) 줄입니다. 이 "더할 때는 조금, 줄일 때는 크게"(AIMD) 덕분에 여러 연결이 대역을 나눠 쓰게 됩니다. 타임아웃이 나면 창을 아주 작게 줄이고 느린 시작부터 다시 합니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 981 AND order_index = 8);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 981, 9, '멀리 있는 지사만 느리다', '같은 서버에서 파일을 받는데 RTT 가 5ms 인 사무실은 빠르고 RTT 가 100ms 인 해외 지사는 아주 느립니다. 손실은 둘 다 거의 없습니다. 창 크기가 같다면 가장 그럴듯한 설명은?', '한 RTT 동안 보낼 수 있는 양은 창 크기만큼입니다.', NULL, NULL, '[]', 'choice', '["처리량은 대략 창 ÷ RTT 라 RTT 가 길면 같은 창으로 덜 보낸다", "먼 거리에서는 TCP 가 UDP 로 바뀌어 느려진다", "해외 회선은 패킷 크기를 반으로 줄이기 때문이다", "RTT 는 처리량과 상관없고 서버 CPU 차이 때문이다"]', 0, 'TCP 는 창만큼 보내고 ACK 를 기다리므로 처리량은 대략 창 ÷ RTT 입니다. RTT 가 20배면 같은 창으로는 처리량이 1/20 입니다. 먼 경로를 꽉 채우려면 창이 대역폭 × RTT(BDP) 만큼 커야 하고, 리눅스는 window scaling 과 버퍼 자동 조절로 창을 키웁니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 981 AND order_index = 9);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 981, 10, '경로를 꽉 채울 창 크기', '대역폭이 100Mbps, RTT 가 40ms 인 경로를 한 연결로 꽉 채우려면 창이 대략 얼마나 커야 할까요?', '대역폭 × RTT 를 바이트로 바꿔 보세요. 100Mbps 는 초당 12.5MB 입니다.', NULL, NULL, '[]', 'choice', '["약 4MB", "약 64KB", "약 50KB", "약 500KB"]', 3, '대역폭 × RTT = 100,000,000 bit/s × 0.04 s = 4,000,000 bit = 500,000 바이트(약 500KB)입니다. 이 값을 BDP 라고 합니다. 옛 TCP 머리말의 창 칸은 최대 64KB 라 window scaling 없이는 이 경로를 채우지 못합니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 981 AND order_index = 10);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 981, 11, 'CUBIC 과 BBR', '리눅스 기본 혼잡 제어인 CUBIC 과 구글이 만든 BBR 의 차이로 알맞은 것은?', '무엇을 혼잡의 신호로 보는지가 다릅니다.', NULL, NULL, '[]', 'choice', '["CUBIC 은 UDP 전송용, BBR 은 TCP 전송용 알고리즘이다", "CUBIC 은 받는 쪽에서, BBR 은 라우터에서 동작한다", "CUBIC 은 손실을 신호로, BBR 은 잰 대역폭과 최소 RTT 로 속도를 정한다", "둘 다 손실이 나면 창을 0 으로 만든다는 점에서 같다"]', 2, 'CUBIC 은 손실이 날 때까지 창을 키우는 손실 기반이라 손실이 조금만 있어도 크게 느려집니다. BBR 은 경로의 병목 대역폭과 최소 RTT 를 재서 그만큼만 보내는 모델 기반이라 무작위 손실이 있는 경로에서 덜 느려집니다. 연결마다 다르게 고를 수 있고(`ss -ti` 첫 칸에 보임), 보내는 쪽의 알고리즘만 영향을 줍니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 981 AND order_index = 11);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 981, 12, '손실 하나가 일어났을 때', '오래 이어지던 전송에서 세그먼트 하나가 사라졌습니다. 뒤 세그먼트들은 잘 도착합니다. 보내는 쪽 TCP 가 겪는 순서로 놓으세요.', '받는 쪽에서 시작해 보내는 쪽의 반응으로 이어집니다. 각 단계는 앞 단계의 결과입니다.', NULL, NULL, '[]', 'order', '["줄어든 혼잡 창으로 다시 천천히 키우기 시작한다", "빠진 세그먼트를 타이머 만료 전에 다시 보낸다", "같은 번호의 ACK 가 연달아 세 번 더 온다", "뒤 세그먼트가 도착해 받는 쪽이 같은 ACK 를 거듭 보낸다"]', NULL, '빠진 뒤의 세그먼트가 도착할 때마다 받는 쪽은 빠진 곳을 가리키는 같은 ACK 를 보냅니다 → 보내는 쪽이 중복 ACK 세 개를 보고 → 타이머를 기다리지 않고 빠진 것을 다시 보내며(빠른 재전송) 손실을 혼잡 신호로 보아 cwnd 를 줄이고 → 재전송이 확인된 뒤 줄어든 창에서 다시 키워 갑니다.', '[3, 2, 1, 0]', NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 981 AND order_index = 12);
