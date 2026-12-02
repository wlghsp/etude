-- 세트 863. 여러 번 실행해도 안전하다 (NOT EXISTS 가드). 원본: scripts/content-gen 의 세트 정의(502~504 는 gen_pilot_sets.py, 그 밖은 new_sets/set863.py). 새 설치는 02_content_snapshot.sql. docs/specs/spec_pilot_gap_sets.md
INSERT INTO quest_set (id, title, description, sandbox_type, category)
SELECT 863, '요청 한도 1: 순간 몰림을 허용할까, 무엇을 기준으로 셀까, 어떤 응답을 줄까, 이벤트 시작 몰림', '요청 한도를 어떤 방식으로, 무엇을 기준으로, 어디에 걸지 조건으로 판단합니다. 앱이 켜질 때의 짧은 몰림, 한 IP 뒤의 수백 명, 한도에 걸린 앱들이 같은 순간에 다시 오는 문제, 오픈 시각에 평소의 수십 배가 몰리는 이벤트를 다룹니다.', 'quiz', '시스템 설계'
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest_set WHERE id = 863);
UPDATE quest_set SET display_order = 827, unit_id = (SELECT id FROM unit WHERE id = 87), icon = '🚦' WHERE id = 863;
ALTER TABLE quest_set ADD COLUMN IF NOT EXISTS use_case VARCHAR(255) NULL;
UPDATE quest_set SET use_case = '사용자나 봇이 API 를 너무 많이 부르거나 이벤트로 요청이 몰릴 때, 한도의 방식·기준·응답을 골라 설명할 수 있어요.' WHERE id = 863;

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 863, 1, '앱이 켜질 때마다 한꺼번에 20번을 부른다', '모바일 앱은 켜질 때 화면을 채우려고 API 를 **한꺼번에 20번** 부르고, 그 뒤로는 평균 **초당 2번**쯤 부릅니다. 지금 한도는 "초당 5번" 이라 앱이 켜질 때마다 15번이 거절되어 빈 화면이 보입니다. 평균은 초당 2번 정도로 묶어 두고 싶습니다. 어떤 방식이 맞을까요?', '평균은 낮게, 잠깐의 몰림은 허용해야 합니다.', NULL, NULL, '[]', 'choice', '["초당 5번 한도를 초당 20번으로 올린다", "요청 사이에 최소 0.5초 간격을 강제한다", "토큰 버킷: 통에 토큰을 최대 20개까지 모아 두고, 초당 2개씩 채운다", "앱이 켜질 때 부르는 20번은 한도 계산에서 빼 주고, 그 뒤 요청만 초당 2번으로 센다"]', 2, '토큰 버킷은 쉬는 동안 토큰을 모아 두었다가 한 번에 쓸 수 있게 해서, 켜질 때 20번은 통과시키고 평균은 채우는 속도(초당 2개)로 묶습니다. 초당 20번으로 올리면 평균도 초당 20번까지 허용됩니다. 0.5초 간격 강제는 켜질 때 20번을 10초에 걸쳐 흘려 화면이 늦게 채워집니다. 켜질 때를 한도에서 빼면 서버는 그 요청이 정말 "켜질 때" 인지 알 수 없어, 누구나 그렇게 부를 수 있습니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 863 AND order_index = 1);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 863, 2, '같은 IP 에서 300명이 들어온다', '사내 서비스 API 에 "IP 하나당 분당 100번" 한도가 있습니다. 그런데 한 고객사 사무실은 300명이 **하나의 공인 IP**(공유기 뒤)로 나와서, 아침마다 이 고객사 전체가 막힙니다. 로그인한 사용자의 요청에는 사용자 ID 가 붙어 있습니다. 어떻게 바꿀까요?', '무엇을 기준으로 세야 "한 사람" 이 될까요?', NULL, NULL, '[]', 'choice', '["IP 한도를 분당 3만 번으로 올린다", "로그인한 요청은 사용자 ID 로 세고, 로그인 전 요청만 IP 로 넉넉하게 센다", "그 고객사 IP 만 한도에서 빼 준다", "로그인 여부와 상관없이 사용자 ID 와 IP 를 함께 묶어 \\"ID+IP\\" 하나로만 센다"]', 1, '한도는 "한 사용자" 를 묶는 기준으로 세야 합니다. 로그인한 요청은 사용자 ID 가 정확하고, 로그인 전(가입·로그인 시도)만 IP 로 세되 공유 IP 를 감안해 넉넉하게 잡습니다. IP 한도를 통째로 올리면 봇 하나가 IP 하나로 3만 번을 부를 수 있습니다. 특정 IP 를 빼 주면 그 사무실의 한 사람이 폭주해도 막을 수 없고, 고객사가 늘 때마다 손으로 관리해야 합니다. ID+IP 로 묶으면 한 사람이 IP 를 바꿀 때마다 새 한도가 생겨 사용자 한도가 새고, IP 를 바꾸는 봇도 막지 못합니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 863 AND order_index = 2);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 863, 3, '한도를 넘은 요청에 어떤 응답을 줄까', '사용자 한 명이 분당 한도를 넘겼습니다. 서버는 멀쩡하고, 이 사용자는 1분이 지나면 다시 부를 수 있습니다. 앱 개발자가 이 응답을 보고 "내가 너무 많이 불렀다" 를 알 수 있어야 합니다. 알맞은 응답은?', '서버 문제인지, 요청한 쪽 문제인지를 상태 코드가 알려 줍니다.', NULL, NULL, '[]', 'choice', '["429 와 다시 불러도 되는 시각", "503 Service Unavailable", "400 Bad Request", "200 OK 와 빈 결과"]', 0, '429 는 "이 클라이언트가 너무 많이 보냈다" 는 뜻이라 원인이 요청한 쪽에 있음을 알려 주고, 다시 불러도 되는 시각(Retry-After 등)을 함께 주면 앱이 그때까지 기다립니다. 503 은 서버가 바빠 누구의 요청도 못 받는 상황이라 개발자가 서버 장애로 오해합니다. 400 은 요청 내용이 틀렸다는 뜻이라 같은 요청을 고쳐 보려 하고, 200 과 빈 결과는 한도에 걸린 것을 숨겨 "결과가 없다" 로 잘못 보여 줍니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 863 AND order_index = 3);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 863, 4, '429 를 받은 앱 1만 개가 정확히 1초 뒤에 다시 온다', '이벤트 시작 순간 몰린 요청에 429 를 주었더니, 앱 1만 개가 모두 **정확히 1초 뒤**에 다시 불러 또 몰리고, 또 429 를 받는 일이 반복됩니다. 서버 쪽에서 할 수 있는 가장 효과적인 일은?', '모두가 같은 순간에 돌아오는 것이 문제입니다.', NULL, NULL, '[]', 'choice', '["429 대신 요청을 30초 동안 붙들고 있다가 처리한다", "1초 뒤에 온 요청은 모두 받아 준다", "한도를 없애고 서버를 1만 대분으로 늘린다", "다시 올 시각을 사용자마다 흩뜨려 429 에 담아 준다"]', 3, '같은 순간에 돌아오는 몰림은 다시 올 시각을 흩뜨려야 풀립니다. 서버가 Retry-After 를 사용자마다 조금씩 다르게 주고 앱이 그 값을 지키면 1만 개가 몇 초에 걸쳐 나눠 들어옵니다(앱 쪽 재시도에 무작위 간격을 더하는 것과 같은 원리). 요청을 붙들고 있으면 서버의 연결과 처리자가 1만 개만큼 묶입니다. 1초 뒤 요청을 다 받으면 몰림이 그대로 서버로 들어오고, 몇 초짜리 몰림에 맞춰 서버를 늘리는 것은 비용이 맞지 않습니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 863 AND order_index = 4);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 863, 5, '표 오픈 10시에 평소의 50배가 몰린다', '공연 표 예매는 매번 **10시 정각**에 열리고, 그 순간 평소의 **50배** 요청이 1~2분 동안 몰립니다. 자동으로 서버를 늘리는 설정이 있지만 새 서버가 뜨기까지 **4분**이 걸립니다. 사용자는 "조금 기다리더라도 공정한 순서" 를 원합니다. 어떻게 대비할까요?', '자동 늘리기가 시간 안에 오는지, 공정한 순서를 무엇이 만드는지 보세요.', NULL, NULL, '[]', 'choice', '["자동 늘리기에 맡기고 4분 동안은 들어오는 요청을 모두 받는다", "10시에 들어온 요청을 무작위로 골라 일부만 받고 나머지는 429 로 거절한다", "미리 늘려 두고, 넘치는 사용자는 대기열로 순번대로 들여보낸다", "사용자마다 분당 한도를 1번으로 줄여 몰림을 줄인다"]', 2, '몰림 시각이 정해져 있으니 미리 늘려 두고, 그래도 넘치는 몫은 대기열로 순번을 주어 차례로 들여보내면 서버는 버티고 사용자는 공정한 순서를 얻습니다. 자동 늘리기는 4분 뒤에야 오는데 몰림은 1~2분이라 그사이 서버가 쓰러집니다. 무작위 거절은 일찍 온 사람과 늦게 온 사람을 구분하지 않아 공정하지 않고, 거절된 사람들이 다시 몰립니다. 분당 1번 한도는 몰림의 크기(사람 수)를 줄이지 못하고 정상 사용도 막습니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 863 AND order_index = 5);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 863, 6, '서버 처리량으로 전체 한도 잡기', 'API 서버 **4대**가 각각 초당 **250건**까지 처리합니다. 한 대가 빠지거나 몰릴 때를 대비해 처리량의 **80%** 만 받기로 했습니다. 서비스 전체의 초당 한도는?', '전체 처리량을 먼저 구하고 비율을 곱합니다.', NULL, NULL, '[]', 'fill', '["800", "1,000", "200", "600"]', NULL, '4 × 250 = 1,000건의 80% 는 800건입니다. 1,000건은 여유 없이 한계까지 받는 값이고, 200건은 서버 한 대 몫입니다. 600건은 한 대가 빠진 상태를 기준으로 한 번 더 줄인 값이라, 여기서는 이미 80% 로 여유를 잡았으니 두 번 줄이게 됩니다.', '[0]', '초당 {0} 건', NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 863 AND order_index = 6);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 863, 7, '요청이 들어와 한도를 거치는 순서', 'API 앞에서 요청 하나가 거치는 검사입니다. 비용이 적은 거절을 먼저 하도록, 들어오는 순서대로 놓으세요.', '사용자별로 세려면 그 사용자가 누구인지 먼저 알아야 합니다.', NULL, NULL, '[]', 'order', '["사용자 ID 별 한도를 센다", "로그인 토큰을 확인해 사용자를 알아낸다", "본 처리를 한다", "IP 별 대량 요청을 앞단에서 거른다"]', NULL, 'IP 별 거르기는 토큰을 확인하는 비용도 쓰지 않고 앞단에서 막으므로 가장 먼저 합니다. 사용자별 한도는 토큰을 확인해 사용자를 알아낸 뒤에만 셀 수 있고, 본 처리는 한도를 통과한 요청만 합니다.', '[3, 1, 0, 2]', NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 863 AND order_index = 7);
