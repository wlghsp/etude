-- 세트 1953. 여러 번 실행해도 안전하다 (NOT EXISTS 가드). 원본: scripts/content-gen 의 세트 정의(502~504 는 gen_pilot_sets.py, 그 밖은 new_sets/set1953.py). 새 설치는 02_content_snapshot.sql. docs/specs/spec_pilot_gap_sets.md
INSERT INTO quest_set (id, title, description, sandbox_type, category)
SELECT 1953, '늘리기와 무너지기: 4분 늦는 자동 확장, 무엇을 보고 늘릴까, 믿을 수 없는 부하 시험, 원인이 사라져도 안 돌아오는 서비스', '자동 확장을 켜 두면 트래픽이 몰려도 괜찮을까요? 서버가 준비되는 동안의 몇 분, 잘못 고른 신호, 봐주는 부하 시험이 어떻게 장애가 되는지 숫자로 따져 봅니다.', 'quiz', '시스템 설계'
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest_set WHERE id = 1953);
UPDATE quest_set SET display_order = 0, unit_id = (SELECT id FROM unit WHERE id = 250), icon = '🎚️' WHERE id = 1953;
ALTER TABLE quest_set ADD COLUMN IF NOT EXISTS use_case VARCHAR(255) NULL;
UPDATE quest_set SET use_case = '"자동 확장이 있으니 괜찮아요" 라는 말에, 몇 분 동안 몇 대가 모자라는지 물을 수 있어요.' WHERE id = 1953;

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1953, 1, '자동 확장이 따라잡는 4분', '서버 한 대가 100 TPS 를 감당합니다. 자동 확장이 늘리기로 정하고 새 서버가 요청을 받기까지 **4분**이 걸립니다. 저녁마다 트래픽이 **1분에 300 TPS 씩** 올라갑니다. 오르는 동안 한순간도 모자라지 않으려면, 지금 필요한 것보다 몇 대를 더 켜 두어야 할까요?', '지금 늘리기로 정한 서버가 도착할 때, 트래픽은 얼마나 더 올라가 있나요?', NULL, NULL, '[]', 'choice', '["12대", "3대", "4대", "30대"]', 0, '4분 뒤의 트래픽은 300 × 4 = **1,200 TPS** 더 많습니다. 그때까지 새 서버는 오지 않으니 1,200 ÷ 100 = **12대**를 미리 켜 두어야 합니다.

여유의 크기는 트래픽의 크기가 아니라 **오르는 속도 × 준비 시간**이 정합니다. 그래서 여유를 줄이는 길도 둘입니다. 준비 시간을 4분에서 1분으로 줄이면 3대로 충분하고, 날마다 같은 시각이라면 그 전에 시간표로 늘려 두면 됩니다.

- 3대는 준비 시간이 1분일 때 맞습니다.
- 4대는 준비 시간의 숫자를 대수로 착각한 값입니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1953 AND order_index = 1);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1953, 2, 'CPU 는 20% 인데 느리다', '주문 서버는 대부분의 시간을 결제사의 답을 **기다리며** 보냅니다. 서버마다 동시에 200건까지 처리합니다. 자동 확장은 "CPU 60% 넘으면 늘리기" 로 되어 있습니다. 결제사가 느려진 날, CPU 는 20% 인데 새 요청이 줄을 서고 서버는 한 대도 늘지 않았습니다. 무엇을 보고 늘려야 할까요?', '이 서버에서 먼저 바닥나는 것은 무엇이었나요?', NULL, NULL, '[]', 'choice', '["CPU 기준을 60% 에서 15% 로 낮춰 더 일찍 늘린다", "최근 5분의 평균 응답 시간을 보고, 평소의 두 배가 되면 서버를 두 대 늘린다", "메모리 사용량을 보고, 80% 를 넘으면 늘린다", "서버마다 처리 중인 요청 수를 보고, 한도의 70% 를 넘으면 늘린다"]', 3, '먼저 바닥난 것은 CPU 가 아니라 **동시에 처리할 자리 200개**입니다. 늘리는 신호는 그 서비스에서 먼저 바닥나는 것이어야 합니다. 140건(70%)에서 늘리면 자리가 남아 있을 때 움직입니다.

- CPU 15% 는 이날은 맞아 보여도, 기다림이 짧은 평소에는 필요 없이 늘립니다. CPU 와 자리가 함께 움직이지 않기 때문입니다.
- 응답 시간은 늘려도 **줄지 않을 수 있는** 값입니다. 결제사가 느린 것이라면 서버를 늘려도 응답은 그대로여서 끝없이 늘립니다. 늘리면 분명히 내려가는 값을 골라야 합니다.
- 메모리는 요청 수와 상관없이 차 있는 일이 많습니다. 요청마다 큰 파일을 메모리에 올리는 서비스라면 맞습니다.

그리고 자리를 늘리면 결제사로 가는 동시 호출도 늘어납니다. 느려진 쪽을 더 누르지 않는지 함께 봐야 합니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1953 AND order_index = 2);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1953, 3, '작업자를 늘리는 신호', '썸네일 작업과 동영상 변환 작업이 각자의 큐에 있습니다. 썸네일은 작업자 하나가 1초에 50건, 동영상은 1분에 1건을 처리합니다. 두 큐 모두 "**밀린 수가 100건을 넘으면** 작업자를 늘리기" 로 정했더니, 썸네일 작업자는 쓸데없이 늘고 동영상은 한 시간 넘게 밀렸습니다. 두 큐에 똑같이 쓸 수 있는 기준은 무엇일까요?', '밀린 100건은 두 큐에서 각각 얼마 동안의 일인가요?', NULL, NULL, '[]', 'choice', '["밀린 수의 기준을 두 큐 모두 10건으로 낮춰, 조금만 밀려도 바로 늘린다", "작업자의 평균 CPU 가 70% 를 넘으면 늘린다", "지금 밀린 것을 다 처리하는 데 걸릴 시간이 목표를 넘으면 늘린다", "들어오는 수가 나가는 수보다 많은 순간마다 늘린다"]', 2, '밀린 100건은 썸네일에서는 100 ÷ 50 = **2초**, 동영상에서는 **100분**의 일입니다. 같은 "100건" 이 전혀 다른 뜻입니다. 손님이 느끼는 것은 건수가 아니라 기다리는 시간이므로, **밀린 수 ÷ 1초에 처리하는 수**로 바꾸면 "5분 안에" 라는 약속 하나로 두 큐를 볼 수 있습니다.

- 10건으로 낮추면 썸네일은 0.2초어치에도 늘고 동영상은 여전히 10분을 기다립니다.
- 작업자는 밀린 일이 있으면 늘 바쁩니다. CPU 는 1분 밀렸는지 하루 밀렸는지 말해 주지 않습니다.
- 들어오는 수가 잠깐 많은 일은 늘 있습니다. 그때마다 늘리면 줄은 거의 없는데 작업자만 출렁입니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1953 AND order_index = 3);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1953, 4, '늘리자마자 줄이는 서버들', '5분마다 요청이 1분씩 몰리는 서비스입니다. 자동 확장은 사용률 70% 가 넘으면 바로 늘리고 40% 아래면 바로 줄입니다. 그래서 몰릴 때마다 서버가 늘었다가 곧 줄고, 다음에 몰릴 때는 다시 모자랍니다. 비용은 조금 더 써도 됩니다. 어떻게 바꿀까요?', '너무 늦게 늘렸을 때와 너무 늦게 줄였을 때, 잃는 것이 각각 무엇인가요?', NULL, NULL, '[]', 'choice', '["늘릴 때도 줄일 때도 10분 평균 사용률을 보고 천천히 움직인다", "늘릴 때는 바로, 줄일 때는 최근 10분에 필요했던 최대 대수까지만 줄인다", "늘리는 기준과 줄이는 기준을 똑같이 55% 로 맞춘다", "줄이는 기준을 60% 로 올려, 남는 서버가 보이면 한 대씩 더 빨리 없앤다"]', 1, '늦게 늘리면 **손님이 기다리고**, 늦게 줄이면 **돈이 조금 더** 듭니다. 잃는 것이 다르니 속도도 달라야 합니다. 최근 10분의 최대로 붙잡아 두면 5분마다 오는 다음 몰림이 그 안에 들어와 서버가 그대로 남아 있습니다.

- 양쪽 다 천천히 하면 출렁임은 없어지지만 1분짜리 몰림은 10분 평균에 묻혀 한 번도 늘지 않습니다. 하루에 걸쳐 천천히 변하는 트래픽이라면 맞습니다.
- 두 기준을 붙이면 55% 근처에서 늘렸다 줄였다를 더 자주 되풀이합니다. 두 기준 사이는 벌려 둡니다.
- 더 빨리 줄이면 다음 몰림에서 다시 모자랍니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1953 AND order_index = 4);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1953, 5, '10,000 TPS 까지 됩니다, 시험에서는', '상품 조회 API 를 시험하니 10,000 TPS 까지 p95 30ms 로 버텼습니다. 출시 첫날, 2,000 TPS 에서 DB CPU 가 100% 가 되었습니다. 시험은 운영과 같은 서버와 같은 크기의 DB 로 했고, 스크립트는 상품 번호 `1001` 을 되풀이해 조회했습니다. 가장 그럴듯한 까닭은 무엇일까요?', '같은 상품만 계속 물으면 그 답은 어디에서 나올까요?', NULL, NULL, '[]', 'choice', '["시험에서는 거의 모든 요청이 캐시에서 끝나 DB 를 부르지 않았다", "시험은 가상 사용자가 적어 연결 수가 부족했다", "운영에서는 사용자가 멀리 있어, 네트워크를 오가는 시간이 더 걸렸다", "운영의 DB 에는 시험 때 없던 인덱스가 걸려 있었다"]', 0, '한 상품만 물으면 첫 번째 말고는 모두 캐시에서 답합니다. DB 는 1초에 몇 번만 불립니다. 진짜 손님은 수십만 가지 상품을 보니 캐시에 없는 것이 많고, 그만큼 DB 로 갑니다. 시험한 것은 상품 조회가 아니라 **캐시 하나의 속도**였습니다.

시험할 때는 운영의 **요청이 흩어진 모양**(인기 상품 몇 %, 처음 보는 상품 몇 %)을 따라야 합니다. 운영 접속 기록의 상품 번호를 그대로 쓰는 것이 가장 쉽습니다. 시험이 끝나면 응답 시간보다 먼저 "**DB 는 몇 번 불렸나**" 를 봅니다.

- 연결 수나 네트워크 거리는 응답을 늦출 수는 있어도 DB 의 CPU 를 다 쓰게 하지는 않습니다.
- 인덱스는 조회를 가볍게 하는 쪽입니다. 반대로 시험에만 있던 인덱스가 운영에 없었다면 의심할 만합니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1953 AND order_index = 5);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1953, 6, '원인은 사라졌는데 30분째', '서버들은 모두 합쳐 1,000 TPS 를 처리합니다. 평소 트래픽은 800 TPS 이고, 부르는 앱은 실패하면 바로 **두 번 더** 시도합니다. DB 가 1분 멈췄다가 완전히 돌아왔는데, 서비스는 30분째 거의 모든 요청이 시간 초과입니다. DB 와 서버는 모두 정상입니다. 무엇을 해야 할까요?', '지금 서버로 들어오는 요청은 1초에 몇 건일까요? 그 수가 1,000 아래로 내려갈 계기가 있나요?', NULL, NULL, '[]', 'choice', '["DB 가 아직 덜 돌아온 것이니 DB 를 다시 시작한다", "서버를 한 대씩 차례로 다시 시작해 쌓인 요청을 비운다", "시간 초과를 두 배로 늘려, 늦더라도 답을 끝까지 받게 해 재시도를 없앤다", "입구에서 요청의 절반을 잠시 거절해 성공이 돌아오면 천천히 연다"]', 3, '모두 실패하면 800건이 저마다 세 번씩 와서 **2,400 TPS** 가 됩니다. 1,000 TPS 밖에 못 하니 대부분 또 실패하고, 실패했으니 또 세 번씩 옵니다. 처음의 원인은 사라졌지만 **실패가 다음 실패를 만들어** 스스로는 돌아오지 못합니다. 이런 상태를 metastable failure 라고 부릅니다.

빠져나오려면 들어오는 양을 1,000 아래로 확실히 끌어내려야 합니다. 절반을 바로 거절하면 받은 요청은 성공하고, 성공하면 재시도가 줄어듭니다. 성공률이 돌아오면 10%씩 엽니다.

- 서버를 한 대씩 다시 시작하면 남은 서버가 더 몰리고, 새로 뜬 서버도 곧바로 2,400 TPS 를 만납니다.
- 시간 초과를 늘리면 서버 안에 머무는 요청이 더 많아져 줄이 길어집니다. 서버에 여유가 있는데 답이 조금 늦을 때 쓰는 방법입니다.

미리 막는 법은 재시도를 전체 요청의 10% 까지만 허용하는 것입니다. 그러면 가장 나쁠 때도 880 TPS 입니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1953 AND order_index = 6);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1953, 7, '시험에 필요한 가상 사용자 수', '가상 사용자 한 명이 "요청하고 답을 받은 뒤 1.8초 화면을 보다가 다시 요청" 을 되풀이합니다. 응답은 0.2초 걸립니다. 500 TPS 를 만들려면 가상 사용자가 몇 명 필요할까요?', '한 명이 한 바퀴 도는 데 몇 초가 걸리나요? 그러면 한 명은 1초에 몇 번 요청하나요?', NULL, NULL, '[]', 'fill', '["0.2초", "1.8초", "2초", "100명", "900명", "1,000명"]', NULL, '한 바퀴가 0.2 + 1.8 = **2초**라 한 명은 1초에 0.5번 요청합니다. 500 TPS 에는 500 × 2 = **1,000명**이 필요합니다. "동시에 있는 수 = 1초에 들어오는 수 × 머무는 시간" 과 같은 식이고, 머무는 시간에 화면을 보는 시간까지 넣은 것입니다.

이 시험에서 응답이 0.2초에서 2.2초로 느려지면 한 바퀴가 4초가 되어 1,000명이 250 TPS 밖에 만들지 못합니다. 느려질수록 덜 보낸다는 것을 기억해 두세요.', '[2, 5]', '한 바퀴는 {0} 이므로 500 × {0} = {1}', NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1953 AND order_index = 7);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1953, 8, '출시 전에 버틸 양을 확인하는 순서', '새 서비스가 이벤트를 버틸지 확인하려 합니다. 목표가 있어야 시험의 끝을 정할 수 있고, 요청의 모양은 목표 TPS 를 채울 재료입니다. 한 대의 한계를 알아야 전체를 어림할 수 있고, 어림이 맞는지는 모두 이어 붙여 시험해 봐야 압니다. 가장 붐빌 때 한 대를 끄는 시험은 그 양을 버티는 것이 확인된 뒤에 합니다.', '앞 단계에서 얻은 숫자를 다음 단계가 씁니다.', NULL, NULL, '[]', 'order', '["전체를 이어 붙여 목표 TPS 까지 올려 본다", "한 대만 놓고 약속이 깨지는 TPS 를 찾는다", "이벤트의 목표 TPS 와 지킬 p95 를 적는다", "목표 TPS 에서 서버 한 대를 꺼 본다", "운영 기록에서 요청 종류와 상품이 흩어진 모양을 뽑는다"]', NULL, '한 대의 한계(예: 400 TPS)를 먼저 알면 전체 시험이 어림과 다를 때 "서버가 아니라 함께 쓰는 DB 나 캐시가 막혔다" 고 바로 알 수 있습니다. 전체 시험만 하면 어디가 막혔는지 모릅니다.

마지막의 한 대 끄기를 자주 빼먹습니다. 버티는 양은 모두 멀쩡할 때의 값이고, 붐비는 날에 서버 한 대가 죽는 일은 드물지 않습니다.', '[2, 4, 1, 0, 3]', NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1953 AND order_index = 8);
