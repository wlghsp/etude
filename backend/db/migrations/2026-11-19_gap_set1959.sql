-- 세트 1959. 여러 번 실행해도 안전하다 (NOT EXISTS 가드). 원본: scripts/content-gen 의 세트 정의(502~504 는 gen_pilot_sets.py, 그 밖은 new_sets/set1959.py). 새 설치는 02_content_snapshot.sql. docs/specs/spec_pilot_gap_sets.md
INSERT INTO quest_set (id, title, description, sandbox_type, category)
SELECT 1959, '설계 한 판: 하루 10억 번의 클릭을 세고 그 수로 돈을 받는 광고 서비스', '세는 일은 쉬워 보입니다. 하지만 센 수로 **돈을 청구**하면, 두 번 센 클릭 하나하나가 돌려줘야 할 돈이 됩니다. 1분 안에 보여 주면서도 한 건도 틀리지 않게 하려면 어떻게 할까요?', 'quiz', '시스템 설계'
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest_set WHERE id = 1959);
UPDATE quest_set SET display_order = 0, unit_id = (SELECT id FROM unit WHERE id = 256), icon = '🧾' WHERE id = 1959;
ALTER TABLE quest_set ADD COLUMN IF NOT EXISTS use_case VARCHAR(255) NULL;
UPDATE quest_set SET use_case = '"빨리 보여 주기" 와 "정확히 청구하기" 를 한 숫자로 해결하려다 둘 다 놓치는 일을 피할 수 있어요.' WHERE id = 1959;

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1959, 1, '0.1% 의 값', '**광고 서비스** · 하루 클릭 10억 번(붐빌 때 초당 5만 번). 클릭 한 번에 평균 500원을 광고주에게 청구합니다. 광고주는 자기 광고의 클릭 수를 1분 안에 보고 싶어 합니다.

같은 클릭이 두 번 전달되어 두 번 세어지는 일이 0.1% 있다고 합시다. 하루에 얼마를 잘못 청구할까요?', '10억의 0.1% 는 100만입니다. 한 건에 500원입니다.', NULL, NULL, '[]', 'fill', '["100만 건", "10만 건", "5억 원", "5천만 원", "반드시 막아야 하는", "무시해도 되는"]', NULL, '10억 × 0.001 = **100만 건**, 100만 × 500원 = 하루 **5억 원**입니다. 동영상의 조회 수였다면 0.1% 는 아무도 모릅니다. 같은 "세기" 인데 그 수로 **무엇을 하는가**에 따라 설계가 달라집니다.', '[0, 2, 4]', '하루에 {0} 이 두 번 세어져 {1} 을 더 청구한다. 그러니 이 서비스에서 중복은 {2} 문제다.', NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1959 AND order_index = 1);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1959, 2, '클릭을 받는 순간', '**광고 서비스** · 하루 클릭 10억 번(붐빌 때 초당 5만 번). 클릭 한 번에 평균 500원을 광고주에게 청구합니다. 광고주는 자기 광고의 클릭 수를 1분 안에 보고 싶어 합니다.

사용자가 광고를 누르면 앱이 클릭마다 번호를 하나 만들어 보내고(답이 없어 다시 보낼 때도 같은 번호), 서버는 클릭을 기록하고 광고주의 페이지로 보내 줍니다. 클릭을 받는 서버가 그 자리에서 해야 할 일은 어디까지일까요?', '사용자는 페이지가 열리기를 기다리고 있습니다. 이 순간에 잃으면 영영 되찾을 수 없는 것은 무엇인가요?', NULL, NULL, '[]', 'choice', '["광고주의 클릭 수를 DB 에서 바로 1 올리고, 그 일이 성공한 것을 확인하면 페이지로 보낸다", "클릭을 번호와 함께 큐에 안전하게 넣고 바로 페이지로 보낸다. 세는 일은 뒤에서 한다", "페이지로 먼저 보내고, 서버 메모리에 모은 클릭을 1분마다 저장한다", "부정 클릭인지 모두 검사한 뒤, 진짜인 것만 기록하고 페이지로 보낸다"]', 1, '그 자리에서는 **잃지 않는 일**만 합니다. 클릭 원본이 안전하게 남아 있으면, 세는 방법이 틀렸더라도 다시 셀 수 있습니다. 앱이 만든 번호를 그대로 남기는 까닭은 뒤에서 중복을 거르기 위해서입니다. 서버가 받을 때마다 번호를 새로 붙이면, 다시 보낸 같은 클릭이 다른 번호를 갖게 됩니다.

- 그 자리에서 1을 올리면 인기 광고 한 줄에 모두가 줄을 서고, 사용자도 함께 기다립니다. 게다가 수만 남아 무엇을 셌는지 나중에 확인할 수 없습니다.
- 메모리에 1분을 모으면 서버 한 대가 죽을 때 그만큼의 돈이 사라집니다. 조회 수라면 괜찮은 방법입니다.
- 부정 클릭 검사는 여러 클릭을 함께 봐야 알 수 있는 것이 많아 나중에 합니다. 원본은 모두 남기고 **표시만** 합니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1959 AND order_index = 2);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1959, 3, '숫자 두 개', '**광고 서비스** · 하루 클릭 10억 번(붐빌 때 초당 5만 번). 클릭 한 번에 평균 500원을 광고주에게 청구합니다. 광고주는 자기 광고의 클릭 수를 1분 안에 보고 싶어 합니다.

광고주는 1분 안에 수를 보고 싶어 하고, 청구는 한 건도 틀리면 안 됩니다. 그런데 어떤 클릭은 지하철에 있던 휴대폰에서 3시간 뒤에 도착하고, 부정 클릭은 하루 뒤에야 드러납니다. 어떻게 할까요?', '1분 안에 "정확한 수" 를 아는 것이 애초에 가능한가요?', NULL, NULL, '[]', 'choice', '["1분마다 어림한 수를 \\"집계 중\\" 으로 보여 주고, 청구는 하루 뒤 원본을 다시 세어 확정한다", "모든 클릭이 올 때까지 기다렸다가 하루 뒤에 정확한 수 하나만 보여 준다", "1분마다 센 수를 확정해 화면에 보여 주고 그대로 청구한다. 그 뒤에 온 늦은 클릭은 버린다", "1분마다 센 수와 다음 날 센 수의 평균으로 청구한다"]', 0, '**빨리 아는 것과 정확히 아는 것은 서로 다른 약속**입니다. 화면의 수는 광고를 계속할지 정하는 데 쓰이니 99% 맞으면 충분합니다. 청구서는 하루 늦어도 되지만 틀리면 안 됩니다. 화면에 "집계 중" 이라고 적어 두 수가 다를 수 있음을 미리 알리는 것까지가 설계입니다.

- 하루 뒤에만 보여 주면 잘못 만든 광고가 하루 종일 돈을 씁니다.
- 1분마다 확정하면 3시간 뒤에 온 클릭의 돈을 못 받고, 부정 클릭의 돈은 받아 버립니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1959 AND order_index = 3);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1959, 4, '두 길이 어긋나지 않게', '**광고 서비스** · 하루 클릭 10억 번(붐빌 때 초당 5만 번). 클릭 한 번에 평균 500원을 광고주에게 청구합니다. 광고주는 자기 광고의 클릭 수를 1분 안에 보고 싶어 합니다.

화면용은 큐에서 읽으며 바로 세고, 청구용은 하루치 원본 파일을 밤에 다시 셉니다. 몇 달이 지나자 두 수가 5% 씩 벌어지기 시작했습니다. 알고 보니 "같은 사람이 10초 안에 다시 누르면 한 번으로 친다" 는 규칙을 밤 프로그램에만 넣었습니다. 다시 벌어지지 않게 하는 가장 좋은 방법은 무엇일까요?', '규칙이 몇 군데에 적혀 있나요?', NULL, NULL, '[]', 'choice', '["두 수가 5% 넘게 다르면 화면의 수에 0.95 를 곱해 보여 준다", "밤 프로그램을 없애고 화면용 수로 청구한다", "규칙을 바꿀 때마다 담당자 두 명이 저마다 두 프로그램을 고치고, 서로의 것을 꼼꼼히 확인한다", "세는 규칙을 한 곳에 두고 두 길이 함께 쓰게 하며, 날마다 두 수를 견줘 차이가 크면 알린다"]', 3, '같은 규칙이 **두 군데**에 있으면 언젠가 하나만 고칩니다. 코드를 함께 쓰거나, 아예 같은 프로그램에 "지금 오는 것" 과 "어제 파일" 을 넣어 두 번 돌립니다. 그래도 늦은 클릭 때문에 조금은 다르니, 얼마나 다른 것이 평소인지 알아 두고 견주는 일도 필요합니다.

- 0.95 를 곱하면 차이가 가려질 뿐 규칙이 또 바뀌면 다시 어긋납니다.
- 밤 프로그램을 없애면 늦은 클릭과 부정 클릭을 반영할 곳이 사라집니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1959 AND order_index = 4);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1959, 5, '유난히 인기 있는 광고', '**광고 서비스** · 하루 클릭 10억 번(붐빌 때 초당 5만 번). 클릭 한 번에 평균 500원을 광고주에게 청구합니다. 광고주는 자기 광고의 클릭 수를 1분 안에 보고 싶어 합니다.

세는 서버 20대가 광고 번호로 일을 나눕니다. 한 광고가 전체 클릭의 30% 를 받자 그 광고를 맡은 서버만 100% 로 일하고 나머지는 한가합니다. 이 광고의 수는 1분마다 하나로 나와야 합니다. 어떻게 할까요?', '한 광고의 클릭을 여러 서버가 나눠 세어도, 마지막에 한 수로 만들 수 있나요?', NULL, NULL, '[]', 'choice', '["세는 서버를 20대에서 100대로 늘린다. 일을 나누는 단위가 다섯 배 잘아지니 저절로 고르게 퍼진다", "광고 번호 대신 클릭 시각으로 일을 나눈다", "클릭마다 여러 서버에 흩어 부분 합을 구하고, 광고마다 한 서버가 그 합들을 더한다", "그 광고의 클릭을 10건 중 1건만 세고 10을 곱한다"]', 2, '더하기는 **나눠서 해도 결과가 같습니다**. 20대가 저마다 1분치를 세어 "이 광고 1만 5천" 하나씩만 넘기면, 마지막 서버는 1분에 스무 개의 수만 더합니다.

- 100대로 늘려도 한 광고는 한 서버로 갑니다. 여러 광고가 고르게 많은 것이라면 이 방법이 맞습니다.
- 시각으로만 나누면 같은 광고가 흩어지는데, 부분 합을 모으는 단계가 없으니 수가 여러 개로 나옵니다.
- 어림해 세는 것은 화면용이라면 쓸 만하지만 청구에는 쓸 수 없습니다.

**서로 다른 사람 수**처럼 그냥 더하면 틀리는 값은 이렇게 할 수 없습니다. 두 서버에 같은 사람이 있을 수 있기 때문입니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1959 AND order_index = 5);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1959, 6, '중복을 거르는 기억은 얼마나 클까', '**광고 서비스** · 하루 클릭 10억 번(붐빌 때 초당 5만 번). 클릭 한 번에 평균 500원을 광고주에게 청구합니다. 광고주는 자기 광고의 클릭 수를 1분 안에 보고 싶어 합니다.

클릭마다 번호가 있으니 이미 본 번호면 버리면 됩니다. 10억 개의 번호를 하루 동안 기억하려고 합니다. 번호 하나에 저장소의 덧붙는 정보까지 약 100바이트입니다. 어떻게 할까요?', '10억 × 100바이트는 얼마인가요? 중복은 대개 얼마 만에 다시 오나요?', NULL, NULL, '[]', 'choice', '["100GB 이지만 돈이 걸린 일이니 하루치 번호를 모두 메모리에 두고, 화면과 청구 모두 이것만으로 거른다", "화면용은 최근 10분의 번호만 메모리에 두고, 청구용은 밤에 원본을 번호로 묶어 완전히 거른다", "너무 크니 중복 거르기를 포기하고, 광고주가 항의하면 돌려준다", "번호 대신 광고 번호와 시각을 견줘 같은 초의 클릭은 하나로 친다"]', 1, '중복은 거의 모두 **몇 초에서 몇 분 안**에 다시 옵니다(답을 못 받아 다시 보낸 것). 10분치면 많아야 5만 × 600 = 3천만 개, 3GB 입니다. 몇 시간 뒤에 온 드문 중복은 밤에 원본 전체를 묶을 때 걸러집니다. 앞에서 두 길을 나눈 덕을 봅니다.

- 100GB 를 메모리에 두는 것도 할 수는 있습니다. 하지만 자정에 걸친 중복과 저장소가 다시 시작하는 순간이 남아, 그것만 믿고 청구할 수는 없습니다.
- 같은 초의 클릭을 하나로 치면 1초에 수천 번 눌리는 인기 광고는 한 번으로 셉니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1959 AND order_index = 6);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1959, 7, '클릭에서 청구서까지', '**광고 서비스** · 하루 클릭 10억 번(붐빌 때 초당 5만 번). 클릭 한 번에 평균 500원을 광고주에게 청구합니다. 광고주는 자기 광고의 클릭 수를 1분 안에 보고 싶어 합니다.

클릭 원본은 어디서도 고치지 않고 남깁니다. 화면용 수가 먼저 나오고, 청구는 하루 뒤 원본을 다시 세어 만듭니다. 청구서를 보내기 전에 두 수를 견줍니다.', '큐에 들어간 클릭은 빨리 세는 길과 파일로 남는 길 양쪽으로 갑니다. 이 문제에서는 화면용을 먼저 놓습니다.', NULL, NULL, '[]', 'order', '["하루치 원본에서 중복과 부정 클릭을 빼고 다시 센다", "1분마다 센 수를 \\"집계 중\\" 으로 광고주 화면에 보인다", "앱이 만든 번호와 함께 클릭을 큐에 안전하게 넣는다", "광고마다 확정한 수로 청구서를 만들어 보낸다", "화면용 수와 견줘 평소보다 크게 다르면 멈추고 사람이 본다"]', NULL, '견주는 단계가 보내기 **앞**에 있어야 합니다. 보낸 청구서를 거두는 일은 계산을 다시 하는 일보다 훨씬 어렵습니다. 돈이 나가는 자리 바로 앞에는 이렇게 멈출 수 있는 문을 하나 둡니다.', '[2, 1, 0, 4, 3]', NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1959 AND order_index = 7);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1959, 8, '세는 프로그램에 버그가 있었다', '**광고 서비스** · 하루 클릭 10억 번(붐빌 때 초당 5만 번). 클릭 한 번에 평균 500원을 광고주에게 청구합니다. 광고주는 자기 광고의 클릭 수를 1분 안에 보고 싶어 합니다.

3일 동안 태블릿에서 온 클릭을 빼고 센 것을 뒤늦게 알았습니다. 청구서는 이미 나갔습니다. 지금까지의 설계 덕에 할 수 있는 가장 좋은 처리는 무엇일까요?', '무엇이 고치지 않은 채 남아 있나요? 이미 보낸 청구서를 고쳐 쓰면 어떤 문제가 생기나요?', NULL, NULL, '[]', 'choice', '["3일치 청구서의 금액을 DB 에서 바로 고쳐 쓴다", "지난달 태블릿 클릭의 비율로 어림한 금액을 다음 달 청구서에 더한다", "버그를 고치고 오늘부터 바르게 센다. 지난 것은 알 방법이 없다", "원본을 다시 세어, 차이를 \\"조정\\" 항목으로 다음 청구서에 넣는다"]', 3, '**원본을 남겼기 때문에** 다시 셀 수 있습니다. 결과(수)만 저장했다면 마지막 보기처럼 할 수밖에 없습니다. 이미 나간 청구서는 상대도 가지고 있는 기록이니 고쳐 쓰지 않고, 차이를 새 줄로 더합니다. 그래야 "왜 금액이 바뀌었나" 를 나중에 설명할 수 있습니다.

- 어림은 화면에는 쓸 수 있어도 청구의 근거가 되지 못합니다.

이 설계의 뼈대는 두 문장입니다. **원본은 고치지 않는다. 수는 언제든 다시 만들 수 있다.**', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1959 AND order_index = 8);
