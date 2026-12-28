-- 세트 1956. 여러 번 실행해도 안전하다 (NOT EXISTS 가드). 원본: scripts/content-gen 의 세트 정의(502~504 는 gen_pilot_sets.py, 그 밖은 new_sets/set1956.py). 새 설치는 02_content_snapshot.sql. docs/specs/spec_pilot_gap_sets.md
INSERT INTO quest_set (id, title, description, sandbox_type, category)
SELECT 1956, '설계 한 판: 하루 2억 건을 나르는 회사 메신저', '회사들이 쓰는 메신저를 처음부터 끝까지 설계합니다. 여덟 문제가 **같은 서비스와 같은 숫자**를 이어 씁니다. 답을 고르기 전에 스스로 그림을 한 번 그려 보세요.', 'quiz', '시스템 설계'
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest_set WHERE id = 1956);
UPDATE quest_set SET display_order = 0, unit_id = (SELECT id FROM unit WHERE id = 256), icon = '💬' WHERE id = 1956;
ALTER TABLE quest_set ADD COLUMN IF NOT EXISTS use_case VARCHAR(255) NULL;
UPDATE quest_set SET use_case = '채팅처럼 익숙한 서비스를 놓고, 조건에서 표와 흐름까지 막히지 않고 이어서 설명할 수 있어요.' WHERE id = 1956;

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1956, 1, '어떤 약속부터 정할까', '**회사 메신저** · 하루 500만 명이 쓰고 한 사람이 하루 40건을 보냅니다. 방은 평균 10명, 가장 큰 방은 5,000명입니다.

설계를 시작하기 전에 세 가지를 물었고 이런 답을 받았습니다. "메시지가 **사라지면 안 됩니다**. 한 방의 메시지는 모두에게 **같은 순서**로 보여야 합니다. 1초쯤 늦는 것은 괜찮습니다."

이 답에서 바로 나오는 설계의 원칙은 무엇일까요?', '서버가 "보냈습니다" 표시를 띄우는 순간, 메시지는 어디에 있어야 할까요?', NULL, NULL, '[]', 'choice', '["받는 사람에게 먼저 전하고, 저장은 한가할 때 몰아서 한다", "모든 방의 모든 메시지에 전 세계에서 하나뿐인 순서를 매긴다", "빠른 것이 가장 중요하므로 메모리에서만 주고받고 하루에 한 번 저장한다", "저장이 끝난 뒤에 \\"보냈습니다\\" 를 띄우고, 그다음에 사람들에게 전한다"]', 3, '"사라지면 안 된다" 는 **저장하기 전에는 성공이라고 말하지 않는다**는 뜻입니다. 저장이 몇 ms 걸려도 1초 늦는 것은 괜찮다고 했으니 여유가 충분합니다.

- 먼저 전하고 나중에 저장하면, 그 사이 서버가 죽었을 때 상대는 봤는데 기록에는 없는 메시지가 생깁니다. 사라져도 되는 "입력 중…" 표시라면 이렇게 합니다.
- 순서는 **한 방 안에서만** 같으면 됩니다. 방과 방 사이의 순서까지 맞추려면 모든 메시지가 한 곳을 지나야 하는데, 아무도 그것을 원하지 않았습니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1956 AND order_index = 1);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1956, 2, '1초에 몇 건을 쓰고 몇 건을 나를까', '**회사 메신저** · 하루 500만 명이 쓰고 한 사람이 하루 40건을 보냅니다. 방은 평균 10명, 가장 큰 방은 5,000명입니다.

한 시간에 하루치의 20% 가 몰린다고 합니다. 붐비는 시간의 숫자를 어림해 빈칸을 채우세요.', '500만 × 40 = 하루 2억 건입니다. 그 20% 가 3,600초에 옵니다. 나르는 수는 쓰는 수에 방의 사람 수를 곱합니다.', NULL, NULL, '[]', 'fill', '["11,000 TPS", "2,300 TPS", "110,000 건/초", "23,000 건/초", "60GB", "6TB"]', NULL, '2억 × 0.2 ÷ 3,600 ≈ **11,000 TPS**, 여기에 10명을 곱하면 **초당 11만 건**을 나릅니다. 저장은 2억 × 300바이트 = **60GB** 이고 1년이면 약 22TB 입니다.

2,300 TPS 는 하루 평균입니다. 숫자가 말해 주는 것은 셋입니다. 쓰기 11,000 은 DB 한 대로 벅찹니다(나눠야 함). 나르기는 쓰기의 열 배입니다(연결을 쥔 서버가 많아야 함). 1년 22TB 는 한 대에 두기 어렵지만 놀랄 만큼 크지는 않습니다.', '[0, 2, 4]', '붐빌 때 쓰기는 약 {0}, 방마다 평균 10명에게 전하면 나르기는 약 {1}. 메시지 하나가 300바이트면 하루에 약 {2} 늘어난다.', NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1956 AND order_index = 2);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1956, 3, '메시지 표의 열쇠', '**회사 메신저** · 하루 500만 명이 쓰고 한 사람이 하루 40건을 보냅니다. 방은 평균 10명, 가장 큰 방은 5,000명입니다.

메시지를 여러 서버에 나눠 저장합니다. 이 표에 오는 질문은 거의 모두 이것입니다. "**이 방의 가장 최근 메시지 50개**", "**이 방에서 이 메시지보다 앞의 50개**". 무엇으로 나누고 무엇으로 정렬할까요?', '질문 하나에 답하려고 몇 대를 찾아가야 하는지, 찾아간 곳에서 50개가 붙어 있는지를 보세요.', NULL, NULL, '[]', 'choice', '["보낸 사람 번호로 나누고, 그 안에서 보낸 시각으로 정렬한다", "방 번호로 나누고, 그 안에서 메시지 번호로 정렬한다", "메시지 번호의 해시로 나누어, 모든 서버에 쓰기를 고르게 퍼뜨린다", "보낸 날짜로 나누고, 그 안에서 방 번호로 정렬한다"]', 1, '방 번호로 나누면 질문 하나가 **한 서버**에서 끝나고, 메시지 번호 순서로 놓여 있으니 붙어 있는 50줄만 읽으면 됩니다.

- 보낸 사람으로 나누면 방 하나를 보려고 그 방 사람들이 흩어진 서버를 모두 찾아가야 합니다. "내가 보낸 메시지 모두 보기" 가 주된 화면이라면 맞습니다.
- 해시로 퍼뜨리면 쓰기는 가장 고르지만 방의 50개가 50곳에 흩어집니다.
- 날짜로 나누면 오늘의 쓰기가 모두 한 서버로 몰립니다. 어제까지의 서버는 놉니다.

남는 걱정은 유난히 큰 방 하나입니다. 5,000명 방에 하루 수만 건이 쌓여도 한 서버에 담기지만, 몇 년이 지나면 한 방이 너무 커집니다. 그래서 실제로는 `방 번호 + 달` 처럼 시간을 섞어 자릅니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1956 AND order_index = 3);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1956, 4, '메시지 하나가 지나는 길', '**회사 메신저** · 하루 500만 명이 쓰고 한 사람이 하루 40건을 보냅니다. 방은 평균 10명, 가장 큰 방은 5,000명입니다.

민지가 방에 "회의 3시로 바꿔요" 를 보냈고, 준호는 다른 서버에 붙어 있습니다. 앞에서 정한 약속(저장된 뒤에 성공을 알림, 한 방은 같은 순서)을 지키는 길을 순서대로 놓으세요. 번호를 매기는 것은 저장의 일부로 그 바로 앞에 하고, 사람들에게 전하는 일은 보낸 사람에게 성공을 알린 뒤에 시작합니다.', '민지의 화면에 "보냈습니다" 가 뜨는 자리를 먼저 정해 보세요.', NULL, NULL, '[]', 'order', '["민지에게 \\"보냈습니다\\" 를 알린다", "방 안에서의 다음 번호를 매긴다", "방 사람들이 붙어 있는 서버를 찾아 메시지를 넘긴다", "번호와 함께 메시지를 저장한다", "준호가 붙은 서버가 준호의 연결로 밀어 넣는다", "민지가 붙은 서버가 메시지를 받는다"]', NULL, '저장과 "보냈습니다" 가 전하기보다 앞에 있습니다. 전하는 길이 어디서 끊기더라도 메시지는 이미 안전합니다. 준호가 다시 붙었을 때 저장된 것을 읽어 가면 됩니다.

실제 서비스는 성공 알리기와 전하기를 동시에 시작하기도 합니다. 중요한 것은 둘 다 **저장 다음**이라는 점입니다.', '[5, 1, 3, 0, 2, 4]', NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1956 AND order_index = 4);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1956, 5, '방 안의 번호를 누가 매길까', '**회사 메신저** · 하루 500만 명이 쓰고 한 사람이 하루 40건을 보냅니다. 방은 평균 10명, 가장 큰 방은 5,000명입니다.

한 방의 메시지는 모두에게 같은 순서로 보여야 합니다. 서버 여러 대가 같은 방의 메시지를 동시에 받습니다. 번호를 어떻게 매길까요?', '두 서버가 거의 같은 순간에 같은 방의 메시지를 받았을 때, 순서를 정하는 곳은 하나인가요?', NULL, NULL, '[]', 'choice', '["보낸 사람의 휴대폰 시각을 번호로 쓴다", "받은 서버가 자기 시계의 시각을 번호로 쓴다", "서비스 전체에 숫자 하나를 두고, 모든 메시지가 그것을 1 올려 쓴다", "방마다 숫자 하나를 두고, 저장할 때 그 숫자를 1 올려 번호로 쓴다"]', 3, '순서를 정하려면 **정하는 곳이 하나**여야 합니다. 방마다 하나면 충분합니다. 방 하나에 1초에 오는 메시지는 많아야 수십 건이라 숫자 하나를 올리는 일은 부담이 없고, 방이 수백만 개라 전체로는 저절로 나뉩니다.

덤도 있습니다. 번호가 1씩 늘어나니 41 다음에 43 을 받은 앱은 **42 가 빠졌다**는 것을 스스로 압니다.

- 휴대폰 시계는 사용자가 바꿀 수 있고 몇 분씩 틀립니다.
- 서버의 시계는 서로 몇 ms 씩 다릅니다. 앞 메시지에 대한 답이 앞 메시지보다 위에 보이는 일이 생깁니다.
- 서비스 전체의 숫자 하나는 1초에 11,000번 올려야 하는 좁은 문이 됩니다. 필요하지 않은 약속(방과 방 사이의 순서)에 값을 치르는 것입니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1956 AND order_index = 5);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1956, 6, '지하철에서 나온 준호', '**회사 메신저** · 하루 500만 명이 쓰고 한 사람이 하루 40건을 보냅니다. 방은 평균 10명, 가장 큰 방은 5,000명입니다.

준호는 10분 동안 연결이 끊겼다가 다시 붙었습니다. 준호의 방은 120개이고 그 사이 7개 방에 새 메시지가 왔습니다. 빠진 메시지를 어떻게 받아 갈까요?', '준호의 앱은 방마다 무엇을 이미 알고 있나요? 서버가 120개 방을 모두 뒤지지 않게 하려면요?', NULL, NULL, '[]', 'choice', '["다시 붙으면 120개 방의 최근 메시지 50개를 모두 다시 받는다", "끊긴 동안의 메시지를 서버가 준호만의 큐에 쌓아 두었다가, 붙는 순간 모두 밀어 넣는다", "방마다 마지막으로 받은 번호를 보내고, 서버는 번호가 더 앞선 방의 메시지만 준다", "끊긴 시각을 보내고, 서버는 그 시각 뒤에 온 메시지를 시각으로 찾아 준다"]', 2, '앱은 방마다 "41번까지 받음" 을 알고 있고 서버는 방마다 지금 번호를 압니다. 견주면 120개 가운데 **7개 방만** 읽으면 됩니다. 앞에서 방마다 번호를 매겨 둔 덕을 여기서 봅니다.

- 모두 다시 받으면 아침 출근 시간에 500만 명이 저마다 6,000건씩 읽어 갑니다. 받을 것은 대부분 이미 가진 것입니다.
- 사람마다 큐를 두는 방법도 실제로 씁니다. 하지만 한 달 쉰 사람의 큐가 끝없이 자라고, 5,000명 방의 메시지 하나를 5,000번 씁니다. 기기가 하나뿐이고 오래 저장하지 않는 메신저라면 맞습니다.
- 시각으로 찾으면 앱과 서버의 시계가 어긋난 만큼 빠지거나 겹칩니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1956 AND order_index = 6);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1956, 7, '5,000명 방에 공지가 올라왔다', '**회사 메신저** · 하루 500만 명이 쓰고 한 사람이 하루 40건을 보냅니다. 방은 평균 10명, 가장 큰 방은 5,000명입니다.

전 직원 5,000명 방에 공지 하나가 올라오면 서버는 5,000개의 연결로 밀어 넣습니다. 그런데 사람들이 저마다 "확인했습니다" 를 1분 동안 답합니다. 이 1분 동안 방 하나가 만드는 나르기는 얼마이고, 어떻게 줄일까요? (붐빌 때 서비스 전체의 나르기는 초당 11만 건)', '답장 5,000건이 저마다 5,000명에게 갑니다. 1초로 나누면 얼마인가요? 사람은 1초에 메시지 몇 개를 읽을 수 있나요?', NULL, NULL, '[]', 'choice', '["약 8만 건/초. 이 방의 메시지 저장소만 샤드 여러 개로 나눠서 쓰기가 한곳에 몰리지 않게 흩는다", "약 42만 건/초. 큰 방은 하나씩 밀지 않고 1초에 한 번 새 번호만 알려 모아서 가져가게 한다", "약 5천 건/초. 전체의 5% 도 안 되니 그대로 두고 지켜본다", "약 42만 건/초. 5,000명 방은 만들지 못하게 100명으로 제한한다"]', 1, '5,000 × 5,000 ÷ 60 ≈ **초당 42만 건**입니다. 방 하나가 서비스 전체의 네 배를 만듭니다. 그런데 화면에서 1초에 80개씩 올라가는 메시지는 아무도 읽지 못합니다. 그래서 큰 방은 "새 번호는 1,234" 만 1초에 한 번 알리면(초당 5천 건), 그 방을 **보고 있는 사람의 앱만** 묶어서 가져갑니다.

- 저장은 1초에 80건이라 문제가 아닙니다. 어려운 것은 쓰기가 아니라 나르기입니다.
- 방을 100명으로 막으면 처음 정한 조건(가장 큰 방 5,000명)을 어깁니다.

평균(방 10명)으로 설계하고 **가장 큰 하나**로 다시 셈해 보는 것이 설계의 절반입니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1956 AND order_index = 7);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1956, 8, '이 설계에서 먼저 무너질 곳', '**회사 메신저** · 하루 500만 명이 쓰고 한 사람이 하루 40건을 보냅니다. 방은 평균 10명, 가장 큰 방은 5,000명입니다.

지금까지의 설계입니다. 연결 서버 100대가 사람들의 연결을 쥐고, "누가 어느 서버에 붙어 있는지" 는 Redis 하나에 있고, 메시지는 방 번호로 나눈 DB 샤드 8개에 저장합니다. 동료가 "**Redis 가 죽으면요?**" 라고 물었습니다. 지금까지 정한 약속에 비춰 가장 알맞은 답은 무엇일까요?', '그 순간 새 메시지는 저장되나요? 바로 전해지나요? 처음에 한 약속은 무엇이었나요?', NULL, NULL, '[]', 'choice', '["바로 밀어 주지 못할 뿐 저장은 됩니다. 그동안은 앱이 몇 초마다 새 번호를 물어 갑니다", "메시지가 사라집니다. 그래서 Redis 를 디스크에 저장하게 하고 백업도 둡니다", "서비스가 멈춥니다. Redis 가 돌아올 때까지 보내기를 막고, 모두에게 점검 화면을 띄웁니다", "아무 일도 없습니다. 연결은 연결 서버가 쥐고 있어 Redis 와는 상관이 없습니다"]', 0, '저장을 먼저 하기로 한 약속 덕에 Redis 가 죽어도 **사라지는 메시지는 없습니다**. 잃는 것은 빠르기뿐입니다. 앱이 몇 초마다 물으면 1초 약속은 잠시 어기지만 대화는 이어집니다. "누가 어디 붙어 있나" 는 연결 서버들이 이미 알고 있는 것을 모아 둔 사본이라, 잃어도 다시 만들 수 있습니다.

- 디스크에 저장해도 되지만, 돌아왔을 때는 그사이 사람들이 옮겨 다녀 낡은 목록입니다.
- 보내기까지 막는 것은 살아 있는 부분을 스스로 끄는 일입니다.
- 다른 서버에 붙은 사람을 찾지 못하니 아무 일도 없지는 않습니다.

무너질 곳을 묻는 질문에는 **무엇을 잃고, 무엇은 지키고, 그동안 어떻게 버티고, 어떻게 돌아오는지**를 차례로 답하면 됩니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1956 AND order_index = 8);
