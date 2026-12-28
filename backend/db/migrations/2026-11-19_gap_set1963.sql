-- 세트 1963. 여러 번 실행해도 안전하다 (NOT EXISTS 가드). 원본: scripts/content-gen 의 세트 정의(502~504 는 gen_pilot_sets.py, 그 밖은 new_sets/set1963.py). 새 설치는 02_content_snapshot.sql. docs/specs/spec_pilot_gap_sets.md
INSERT INTO quest_set (id, title, description, sandbox_type, category)
SELECT 1963, '남의 설계안 읽기: 그럴듯한 문장에서 먼저 무너질 곳 찾기', '설계안의 문장은 대부분 그럴듯합니다. 읽는 사람이 할 일은 문장마다 **"언제 이 말이 틀리지?"** 를 묻는 것입니다. 설계 면접에서도, 동료의 문서에서도 같은 눈을 씁니다.', 'quiz', '시스템 설계'
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest_set WHERE id = 1963);
UPDATE quest_set SET display_order = 0, unit_id = (SELECT id FROM unit WHERE id = 256), icon = '🔎' WHERE id = 1963;
ALTER TABLE quest_set ADD COLUMN IF NOT EXISTS use_case VARCHAR(255) NULL;
UPDATE quest_set SET use_case = '동료의 설계안을 받았을 때 "좋아 보여요" 대신, 어떤 순간에 무엇이 무너지는지 한 문장으로 짚어 줄 수 있어요.' WHERE id = 1963;

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1963, 1, '"캐시가 받아 주므로 DB 는 넉넉합니다"', '설계안에 이렇게 적혀 있습니다. "읽기는 1초에 10,000건이고, 캐시 서버 한 대가 90% 를 받습니다. DB 에는 1,000건만 가고 DB 는 2,000건까지 버티므로 넉넉합니다." 계산은 맞습니다. 이 문장이 틀리게 되는 순간은 언제일까요?', '보기마다 DB 로 가는 건수를 셈해 보세요.', NULL, NULL, '[]', 'choice', '["읽기가 1초에 12,000건으로 늘어날 때", "DB 가 1초에 1,500건을 받게 될 때", "캐시 서버를 새 판으로 바꾸느라 다시 켤 때", "캐시의 적중률이 85% 로 조금 내려갈 때"]', 2, '다시 켠 캐시는 **비어 있습니다**. 10,000건이 모두 DB 로 가고, 버티는 양의 5배입니다. DB 가 답을 못 주니 캐시도 채워지지 않습니다. 평소의 숫자만 있고 **캐시가 없는 순간의 숫자**가 없는 설계안입니다.

- 12,000건이면 DB 에는 1,200건, 적중률 85% 면 1,500건이라 둘 다 버팁니다.

고치는 길은 캐시를 두 대로 나누기, 같은 값을 찾는 요청을 하나로 합치기, 들어오는 양을 막아 두고 천천히 채우기입니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1963 AND order_index = 1);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1963, 2, '"메일은 뒤에서 보내므로 빠릅니다"', '"주문을 저장하면 바로 답하고, 확인 메일은 웹 서버 안의 목록에 넣어 뒤에서 도는 스레드가 보냅니다. 메일이 느려도 주문은 빠릅니다." 배포는 하루에 세 번 합니다. 가장 먼저 물을 것은 무엇일까요?', '목록은 어디에 있나요? 그 서버가 다시 켜지면 어떻게 되나요?', NULL, NULL, '[]', 'choice', '["스레드가 하나면 메일이 느리게 나갈 텐데 스레드를 몇 개로 늘릴 계획인지", "배포로 서버가 다시 켜질 때 목록에 남은 메일은 어떻게 되는지", "메일 회사가 초당 몇 통까지 받아 주는지 확인했는지", "메일의 글꼴과 그림이 모든 앱에서 똑같이 보이는지"]', 1, '목록이 **메모리**에 있으니 배포 때마다 남은 메일이 사라집니다. 하루 세 번, 아무 오류도 남지 않고요. 손님이 "메일이 안 왔어요" 라고 해야 압니다. 주문과 함께 DB 표에 적어 두거나 디스크에 남기는 큐에 넣습니다.

- 스레드 수와 메일 회사의 한도도 좋은 질문이지만, 틀렸을 때 늦어질 뿐입니다. 사라지는 것이 먼저입니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1963 AND order_index = 2);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1963, 3, '식당 메뉴 앱의 설계안', '직원 300명이 점심 메뉴를 보는 앱입니다. 설계안에는 서비스 5개, Kafka, 샤드 8개로 나눈 DB, 지역 두 곳이 그려져 있습니다. 틀린 화살표는 없습니다. 어떤 의견이 가장 도움이 될까요?', '300명이 11시 50분부터 10분 동안 한 번씩 본다면 1초에 몇 건인가요?', NULL, NULL, '[]', 'choice', '["\\"1초에 1건도 안 되는데, 앱 하나와 DB 하나로 못 하는 것이 무엇인가요?\\"", "\\"Kafka 의 파티션 수와 보관 기간이 적혀 있지 않으니 더해 주세요\\"", "\\"지역이 두 곳이면 메뉴가 어긋날 수 있으니 합의 알고리즘을 더해 주세요\\"", "\\"요즘 많이 쓰는 구조라 나중을 위해서도 좋습니다\\""]', 0, '300 ÷ 600초 = 1초에 **0.5건**입니다. 앱 하나와 DB 하나면 됩니다. 상자가 많은 설계안에서는 **상자마다 "이것이 없으면 무엇이 안 되나요?"** 를 묻습니다. 답이 없는 상자는 지웁니다.

- 파티션 수를 더 적는 것은 필요 없는 것을 더 자세히 그리는 일입니다. 이벤트가 정말 많은 서비스였다면 꼭 물어야 할 질문입니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1963 AND order_index = 3);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1963, 4, '"삭제하면 DB 에서 지웁니다"', '사진 공유 서비스의 설계안입니다. "사진은 저장소에 두고, 주소는 짐작할 수 없는 긴 글자입니다. CDN 이 1년 동안 캐시합니다. 사용자가 삭제하면 DB 의 줄을 지웁니다." 사용자가 잘못 올린 신분증 사진을 지웠습니다. 무슨 일이 생길까요?', '살펴볼 곳은 DB, 저장소, CDN 세 곳입니다. DB 에 있는 것은 사진인가요, 주소인가요?', NULL, NULL, '[]', 'choice', '["CDN 이 DB 를 확인하고 사진을 곧바로 지우므로 아무도 볼 수 없다", "저장소의 사진은 남지만 짐작할 수 없는 주소라 이미 받은 사람도 볼 수 없다", "DB 의 줄이 사라져 다른 사진들의 주소까지 함께 깨진다", "목록에서는 사라지지만, 주소를 가진 사람은 여전히 사진을 볼 수 있다"]', 3, 'DB 에서 지운 것은 **가리키는 표지**뿐입니다. 저장소의 원본과 CDN 의 사본이 그대로라 메신저로 주소를 받은 사람은 원본과 CDN 의 사본이 모두 사라지기 전까지 계속 볼 수 있습니다. 지우기는 만들기의 반대가 아니라 따로 설계할 일입니다. 저장소에서 지우고, CDN 에 지우라고 알리고, 실패하면 다시 하도록 할 일로 남깁니다.

- 긴 주소는 짐작을 막을 뿐, 이미 받은 사람을 막지 못합니다.

설계안에 **저장하는 곳이 셋이면 지우는 줄도 셋**이어야 합니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1963 AND order_index = 4);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1963, 5, '제한 시간을 겹쳐 읽기', '설계안에 제한 시간이 흩어져 있습니다. "앱은 서버의 답을 **3초** 기다린다." "서버는 결제 회사의 답을 한 번에 **5초** 기다리고, 실패하면 한 번 더 부른다(모두 두 번)." 결제 회사가 멈췄다고 합시다.', '손님 쪽에서 포기하는 때와 서버가 포기하는 때를 따로 셈하세요. 고칠 때는 두 번을 다 해도 3초 안이어야 합니다.', NULL, NULL, '[]', 'fill', '["3초", "5초", "10초", "15초", "1초", "2초"]', NULL, '손님은 **3초**에 실패를 보고 다시 누릅니다. 서버는 5 × 2 = **10초** 동안 첫 요청에 매달려 있으니 한 손님이 서버의 자리를 몇 개씩 차지합니다. **1초**씩 두 번이면 2초라 앱이 포기하기 전에 "잠시 뒤에 다시" 라고 답할 수 있습니다. 2초씩이면 4초라 늦습니다.

바깥쪽의 제한 시간이 안쪽을 모두 더한 것보다 길어야 합니다. 결제라면 다시 부를 때 같은 주문 번호를 보내 두 번 빠지지 않게 하는 것도 물어보세요.', '[0, 2, 4]', '손님은 {0} 뒤에 실패를 보지만 서버는 {1} 까지 매달려 있다. 다시 부르기를 그대로 둔다면 한 번에 {2} 만 기다려야 앱보다 먼저 답할 수 있다.', NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1963 AND order_index = 5);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1963, 6, '"서버가 이상하면 자동으로 뺍니다"', '"로드밸런서가 5초마다 모든 웹 서버의 `/health` 를 부르고, 실패한 서버는 뺍니다. `/health` 는 DB 에 조회 한 번을 해서 1초 안에 되면 정상입니다." 웹 서버 10대가 **같은 DB 하나**를 씁니다. 페이지의 절반은 DB 없이도 나옵니다. DB 가 30초 동안 느려져 조회에 2초가 걸리면 어떻게 될까요?', '열 대의 검사 결과가 같을까요, 다를까요?', NULL, NULL, '[]', 'choice', '["느린 서버 몇 대만 빠지고 나머지가 받는다", "열 대가 한꺼번에 빠져 DB 가 필요 없는 페이지까지 안 나온다", "DB 가 느린 동안 DB 가 필요한 페이지만 조금 늦게 나오고 나머지는 그대로다", "로드밸런서가 DB 를 다시 켜서 곧 돌아온다"]', 1, '열 대가 같은 DB 를 보니 검사도 **함께 실패**합니다. 받을 서버가 하나도 없어, 느려졌을 뿐인 일이 전체 멈춤이 됩니다. 검사는 "이 서버를 빼면 나아지는가" 를 물어야 합니다. 서버마다 다른 것(프로세스가 답하는지, 디스크가 찼는지)은 넣고, 모두가 함께 쓰는 것은 경보로 따로 봅니다.

- 서버 한 대의 연결 설정이 틀려 그 서버만 DB 에 못 가는 경우라면 DB 검사가 도움이 됩니다. 그래서 모두 실패하면 빼지 않는 기능을 가진 로드밸런서도 있습니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1963 AND order_index = 6);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1963, 7, '찾은 것을 말하는 순서', '쇼핑몰 설계안을 읽고 다섯 가지를 찾았습니다. 회의는 30분이라 뒤의 것은 다루지 못할 수도 있습니다. 급한 것부터 놓으세요.', '되돌릴 수 없는 손해, 곧 멈추는 것, 한참 뒤에 닥치는 것, 취향의 차례로 봅니다.', NULL, NULL, '[]', 'order', '["3년 뒤에는 로그 디스크가 찬다", "손님이 버튼을 두 번 누르면 돈이 두 번 빠진다", "그림의 화살표가 점선이라 읽기 불편하다", "다음 달 할인 행사의 예상 요청은 서버가 버티는 양의 두 배다", "운영자가 매주 손으로 해야 하는 일이 하나 있다"]', NULL, '돈이 두 번 빠지는 것은 첫날부터 일어나고 되돌리려면 손님마다 사과해야 합니다. 행사는 **날짜가 정해져** 있습니다. 매주 하는 손일은 멈추지는 않지만 곧 시작되고, 디스크는 3년 안에 고치면 됩니다. 화살표는 회의가 끝난 뒤 글로 남겨도 충분합니다.

찾은 순서대로 말하면 화살표 이야기로 10분이 지나갑니다.', '[1, 3, 4, 0, 2]', NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1963 AND order_index = 7);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1963, 8, '어떻게 말해야 고쳐질까', '동료의 설계안에서 "재고를 조회해서 1개 이상이면 1을 뺀다" 는 문장을 찾았습니다. 두 사람이 동시에 사면 문제가 될 것 같습니다. 어떤 의견이 가장 좋을까요?', '읽은 사람이 무엇이 문제인지 알고, 내가 틀렸다면 그것도 알려 줄 수 있어야 합니다.', NULL, NULL, '[]', 'choice', '["\\"동시성을 고려해 주세요\\"", "\\"이 설계는 틀렸습니다. 분산 락을 쓰셔야 합니다\\"", "\\"전체적으로 아주 좋습니다. 재고를 다루는 쪽만 한 번 더 꼼꼼히 살펴봐 주세요\\"", "\\"재고가 1개일 때 두 요청이 함께 1을 읽으면 둘 다 성공하지 않나요?\\""]', 3, '**구체적인 순간**을 들어 물으면 상대가 머릿속에서 그대로 돌려 볼 수 있습니다. 맞으면 바로 알아듣고, 이미 막아 두었다면 "그 조회가 잠금을 잡습니다" 라고 답할 수 있습니다.

- "동시성을 고려해 주세요" 와 "꼼꼼히 살펴봐 주세요" 는 무엇을 하라는 것인지 알 수 없습니다.
- 방법을 정해 주면 더 쉬운 길(조건을 붙인 `UPDATE` 한 줄)을 놓칩니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1963 AND order_index = 8);
