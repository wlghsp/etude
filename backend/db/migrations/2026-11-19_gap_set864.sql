-- 세트 864. 여러 번 실행해도 안전하다 (NOT EXISTS 가드). 원본: scripts/content-gen 의 세트 정의(502~504 는 gen_pilot_sets.py, 그 밖은 new_sets/set864.py). 새 설치는 02_content_snapshot.sql. docs/specs/spec_pilot_gap_sets.md
INSERT INTO quest_set (id, title, description, sandbox_type, category)
SELECT 864, '요청 한도 2: 넘칠 때 무엇부터 버릴까, 무거운 요청, 바깥 API 의 한도, 남은 횟수, 대기 시간', '한도를 넘어 넘친 요청을 어떻게 다룰지 조건으로 판단합니다. 오래 기다린 요청과 덜 중요한 요청부터 버리기, 요청마다 비용이 다를 때 한도를 세는 법, 우리가 부르는 바깥 API 의 한도를 넘지 않게 내보내기, 앱에 남은 횟수를 알려 주기, 대기열에서 기다릴 시간 어림을 다룹니다.', 'quiz', '시스템 설계'
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest_set WHERE id = 864);
UPDATE quest_set SET display_order = 828, unit_id = (SELECT id FROM unit WHERE id = 87), icon = '🚥' WHERE id = 864;
ALTER TABLE quest_set ADD COLUMN IF NOT EXISTS use_case VARCHAR(255) NULL;
UPDATE quest_set SET use_case = '요청이 넘쳐 다 받을 수 없을 때, 무엇부터 버리고 바깥 API 한도는 어떻게 지킬지 정할 수 있어요.' WHERE id = 864;

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 864, 1, '줄이 길어져 앞의 요청이 30초째 기다린다', '과부하 때 API 서버의 대기 줄이 길어져, 줄 앞쪽 요청은 이미 **30초**를 기다렸습니다. 앱은 요청을 보낸 뒤 **10초**가 지나면 포기하고 다시 보냅니다. 서버는 줄의 앞에서부터 차례로 처리하고 있습니다. 무엇을 바꿀까요?', '30초 기다린 요청을 지금 처리하면 그 결과를 누가 받을까요?', NULL, NULL, '[]', 'choice', '["줄을 더 길게 만들어 요청을 하나도 버리지 않는다", "오래 기다린 요청일수록 먼저 처리하도록 지금 순서를 그대로 둔다", "앱의 포기 시간을 10초에서 60초로 늘리게 하고 서버는 그대로 둔다", "10초 넘게 기다린 요청은 버리고, 남은 요청부터 처리한다"]', 3, '앱이 이미 포기한 요청을 처리하면 결과를 받을 사람이 없는데 서버의 시간만 쓰고, 그동안 아직 기다리는 요청까지 늦어져 모두가 포기하는 악순환이 생깁니다. 받는 쪽이 기다리지 않는 요청은 버리는 것(부하 버리기)이 처리량을 살립니다. 줄을 늘리면 기다리는 시간만 더 길어지고, 앱의 포기 시간을 늘려도 서버가 처리할 수 있는 양은 그대로라 줄만 길어집니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 864 AND order_index = 1);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 864, 2, '과부하 때 결제와 추천 가운데 무엇부터 거절할까', '쇼핑몰 API 서버 한 무리가 결제, 장바구니, 상품 추천을 함께 처리합니다. 큰 행사에서 처리량을 넘는 요청이 들어와 일부를 거절해야 합니다. 추천이 빠지면 화면에 "인기 상품" 이 대신 나옵니다. 어떻게 거절할까요?', '빠져도 되는 기능과 빠지면 매출이 사라지는 기능을 나눠 보세요.', NULL, NULL, '[]', 'choice', '["기능과 상관없이 들어온 순서대로 받고, 처리량을 넘치는 요청은 모두 그대로 거절한다", "결제가 가장 무거우니 결제부터 거절해 서버 부담을 줄인다", "중요도를 붙여, 넘칠 때 추천부터 거절하고 결제는 끝까지 받는다", "모든 기능의 한도를 똑같이 절반으로 줄인다"]', 2, '과부하 때는 덜 중요한 요청부터 거절해야 중요한 요청이 살아남습니다. 추천은 빠져도 대체 화면이 있고, 결제는 빠지면 매출과 신뢰가 바로 사라집니다. 들어온 순서나 일괄 절반은 결제와 추천을 똑같이 잃게 만들고, 무거운 결제부터 거절하는 것은 서버를 살리느라 가장 중요한 기능을 버리는 것입니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 864 AND order_index = 2);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 864, 3, '검색 한 번과 상품 조회 한 번을 똑같이 센다', '공개 API 의 한도는 "사용자마다 분당 600번" 입니다. 상품 조회는 1ms 면 끝나지만, 조건이 많은 검색은 한 번에 200ms 동안 DB 를 씁니다. 어떤 봇이 검색만 분당 600번 불러 DB 가 바빠졌는데, 한도에는 걸리지 않습니다. 어떻게 바꿀까요?', '횟수가 아니라 서버가 쓰는 비용을 세면 어떨까요?', NULL, NULL, '[]', 'choice', '["모든 요청의 한도를 분당 60번으로 줄인다", "요청마다 무게를 정해, 검색은 더 많은 칸을 쓰게 한다", "검색 API 를 없애고 상품 조회만 남긴다", "DB 가 바빠질 때마다 그 봇의 IP 를 찾아서 방화벽에서 하나씩 손으로 막는다"]', 1, '요청마다 무게를 두면 가벼운 조회는 많이, 무거운 검색은 적게 허용해 같은 한도 안에서 실제 비용을 묶습니다. 모든 한도를 줄이면 조회만 하는 정상 사용자까지 막힙니다. 검색을 없애는 것은 기능을 버리는 것이고, IP 를 손으로 막는 것은 IP 를 바꾸는 봇을 따라가지 못합니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 864 AND order_index = 3);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 864, 4, '우리가 부르는 문자 발송 API 의 한도가 초당 100건이다', '우리 서비스는 바깥 문자 발송 API 를 부르는데, 그 API 는 **초당 100건**을 넘으면 거절하고 1분 동안 막습니다. 우리 서버 10대가 각자 필요할 때 바로 부르다 보니, 가끔 합이 초당 100건을 넘어 1분씩 문자가 끊깁니다. 어떻게 할까요?', '여러 서버의 합이 한도를 넘지 않게 해야 합니다.', NULL, NULL, '[]', 'choice', '["발송을 큐에 넣고, 공유 토큰 버킷으로 초당 90건까지만 보낸다", "서버마다 초당 10건씩만 보내게 각 서버의 코드에 정해 둔다", "바깥 API 가 거절하면 곧바로 다시 보내서, 문자가 끊기는 시간을 줄인다", "바깥 API 를 부르는 서버를 10대에서 20대로 늘린다"]', 0, '보내는 쪽 전체의 속도를 한곳(큐 + 공유 토큰 버킷)에서 정하면, 서버가 몇 대든 합이 초당 90건(여유를 둔 값)을 넘지 않고 넘친 요청은 큐에서 기다립니다. 서버마다 10건으로 나누면 한 서버에 요청이 몰릴 때 그 서버는 기다리는데 다른 서버의 몫은 놀고, 서버 수가 바뀔 때마다 고쳐야 합니다. 곧바로 다시 보내면 막힌 1분이 더 길어지고, 서버를 늘리면 합이 더 쉽게 넘습니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 864 AND order_index = 4);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 864, 5, '한도에 걸리기 전에 앱이 알 수 있게 하려면', '파트너사 앱 개발자들이 "한도에 걸려야만 한도를 알게 된다. 미리 속도를 줄이고 싶다" 고 요청했습니다. 한도는 사용자마다 분당 600번입니다. 무엇을 주면 될까요?', '앱이 속도를 조절하려면 지금 얼마나 남았는지 알아야 합니다.', NULL, NULL, '[]', 'choice', '["지금처럼 한도를 넘었을 때만 429 와 함께 남은 횟수 0 을 알려 준다", "한도 값을 문서에만 적어 두고 응답에는 아무것도 주지 않는다", "남은 횟수가 10번 아래로 떨어지면 응답을 일부러 1초씩 늦춘다", "모든 응답에 남은 횟수와 창이 초기화되는 시각을 헤더로 함께 준다"]', 3, '모든 응답에 남은 횟수와 초기화 시각(예: RateLimit 계열 헤더)을 주면 앱이 한도에 닿기 전에 스스로 속도를 줄입니다. 넘었을 때만 알려 주는 것은 지금과 같습니다. 문서만으로는 앱이 지금까지 몇 번 썼는지 알 수 없고, 응답을 몰래 늦추면 앱은 이유를 모른 채 느려진다고 느낍니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 864 AND order_index = 5);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 864, 6, '대기열에서 기다릴 시간 어림하기', '표 오픈 순간 대기열에 **30,000명**이 줄을 섰고, 서버는 **초당 500명**씩 들여보냅니다. 맨 뒤 사람은 대략 몇 초를 기다릴까요?', '줄 선 사람 수를 들여보내는 속도로 나눕니다.', NULL, NULL, '[]', 'fill', '["60", "1", "15000", "8"]', NULL, '30,000 ÷ 500 = 60초, 1분입니다. 대기 화면에 이 값을 보여 주면 사람들이 새로고침으로 다시 몰리는 것을 줄일 수 있습니다. 1 은 분 단위로 바꾼 값이라 초로는 틀리고, 15,000 은 곱한 값, 8 은 속도를 60 으로 나눈 값으로 뜻이 없습니다.', '[0]', '약 {0} 초', NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 864 AND order_index = 6);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 864, 7, '바깥 API 한도에 맞춰 발송하는 흐름', '4번처럼 큐와 공유 토큰 버킷으로 문자를 보냅니다. 한 건이 나가기까지의 순서대로 놓으세요.', '토큰을 받아야 보낼 수 있습니다.', NULL, NULL, '[]', 'order', '["토큰 버킷에서 토큰 하나를 받는다(없으면 생길 때까지 기다린다)", "발송 결과를 확인하고 발송 기록을 남긴다", "서버가 발송 요청을 큐에 넣는다", "문자 발송 API 를 부른다"]', NULL, '큐에 넣은 요청만 작업자가 토큰을 받아 보낼 차례가 되고, 토큰을 받은 뒤에만 바깥 API 를 불러야 전체 속도가 한도 안에 머뭅니다. 발송 결과는 API 를 부른 뒤에야 확인할 수 있습니다.', '[2, 0, 3, 1]', NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 864 AND order_index = 7);
