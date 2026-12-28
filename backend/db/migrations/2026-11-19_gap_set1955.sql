-- 세트 1955. 여러 번 실행해도 안전하다 (NOT EXISTS 가드). 원본: scripts/content-gen 의 세트 정의(502~504 는 gen_pilot_sets.py, 그 밖은 new_sets/set1955.py). 새 설치는 02_content_snapshot.sql. docs/specs/spec_pilot_gap_sets.md
INSERT INTO quest_set (id, title, description, sandbox_type, category)
SELECT 1955, '설계 한 판의 순서: 무엇을 되묻고, 어떤 숫자를 구하고, 어디를 깊게 볼까', '"사진 공유 서비스를 설계해 보세요" 라는 한 문장에서 무엇부터 해야 할까요? 이 단원은 부품 하나가 아니라 **시스템 하나를 끝까지** 설계합니다. 첫 세트에서는 그 길을 익힙니다.', 'quiz', '시스템 설계'
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest_set WHERE id = 1955);
UPDATE quest_set SET display_order = 0, unit_id = (SELECT id FROM unit WHERE id = 256), icon = '🗺️' WHERE id = 1955;
ALTER TABLE quest_set ADD COLUMN IF NOT EXISTS use_case VARCHAR(255) NULL;
UPDATE quest_set SET use_case = '한 문장짜리 요청을 받았을 때 기술 이름부터 꺼내지 않고, 답을 가르는 질문 몇 개로 시작할 수 있어요.' WHERE id = 1955;

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1955, 1, '사진 공유 서비스를 만들어 주세요', '"친구끼리 사진을 올리고 보는 서비스" 를 설계하라는 한 문장을 받았습니다. 되물을 시간은 질문 두 개뿐입니다. 어떤 두 질문이 설계를 가장 많이 바꿀까요?', '답이 달라졌을 때 그림 전체가 달라지는 질문인가요, 상자 하나의 이름만 달라지는 질문인가요?', NULL, NULL, '[]', 'choice', '["\\"서버는 어떤 언어와 프레임워크로 만드나요?\\" 와 \\"클라우드는 어디를 쓰고 있나요, 직접 둔 서버도 있나요?\\"", "\\"사진에 필터를 넣나요?\\" 와 \\"댓글에 이모지를 쓸 수 있나요?\\"", "\\"하루에 몇 명이 올리고 몇 명이 보나요?\\" 와 \\"올린 사진이 친구에게 얼마나 늦게 보여도 되나요?\\"", "\\"DB 는 관계형인가요, 문서형인가요?\\" 와 \\"캐시는 Redis 로 할까요?\\""]', 2, '보는 사람이 올리는 사람의 100배인지 2배인지에 따라 미리 만들어 둘지, 볼 때 만들지가 갈립니다. 1초 안에 보여야 하는지 1분 늦어도 되는지에 따라 큐를 쓸 수 있는지가 갈립니다. **양과 비율**, **얼마나 늦거나 틀려도 되는가** 가 그림을 정합니다.

- 언어와 클라우드는 그림이 나온 뒤에 정해도 그림이 거의 바뀌지 않습니다.
- 필터와 이모지는 기능의 목록입니다. 시간이 있다면 "이번에 만들 것과 만들지 않을 것" 을 정할 때 묻습니다.
- DB 와 캐시의 종류는 상대가 정해 줄 조건이 아니라 **내가 답해야 할 것**입니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1955 AND order_index = 1);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1955, 2, '말하지 않은 조건', '"은행 앱의 이체 내역 화면을 설계해 주세요. 하루 200만 명이 봅니다." 라는 요청을 받았습니다. 상대가 말하지 않았지만 설계를 가장 크게 바꾸므로 **먼저 확인해야 할 것**은 무엇일까요?', '방금 이체한 사람이 이 화면을 열었는데 내역이 없다면 어떤 일이 벌어질까요?', NULL, NULL, '[]', 'choice', '["화면에 한 번에 몇 줄을 보여 줄지", "이체 직후 내역을 열었을 때 방금 한 이체가 꼭 보여야 하는지", "앱이 아이폰과 안드로이드, 태블릿 화면까지 모두 지원해야 하는지", "오래된 내역에 광고를 끼워 넣을 수 있는지"]', 1, '방금 보낸 돈이 안 보이면 사람은 **다시 보냅니다**. 그래서 "방금 쓴 것은 바로 보여야 한다" 가 맞다면 밀릴 수 있는 복제본이나 캐시에서 읽을 수 없는 순간이 생기고, 읽는 길을 둘로 나눠야 합니다. 하루 200만 명이라는 숫자보다 이 조건 하나가 그림을 더 바꿉니다.

- 몇 줄을 보여 줄지는 한 번에 읽는 양을 조금 바꿉니다. 기본값을 정해 두고 넘어가도 됩니다.
- 앱의 종류는 서버의 그림에 거의 영향이 없습니다.

돈, 재고, 권한이 나오면 "틀리거나 늦으면 무슨 일이 생기나요?" 를 먼저 묻는 습관을 들이세요.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1955 AND order_index = 2);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1955, 3, '숫자는 왜 구할까', '사진 서비스에서 하루에 올라오는 사진은 200만 장, 한 장은 평균 2MB, 하루에 보는 횟수는 4억 번입니다. 계산해 보니 이렇습니다.

- 올리기: 평균 약 23 TPS
- 보기: 평균 약 4,600 TPS, 붐빌 때 약 14,000 TPS
- 저장: 하루 4TB, 1년 약 1.5PB
- 붐빌 때 내보내는 양: 14,000 × 2MB = 초당 28GB

이 숫자들에서 끌어낼 **첫 번째 결정**으로 가장 알맞은 것은 무엇일까요?', '네 숫자 가운데 "평범한 서버 몇 대" 로 감당할 수 없는 것은 어느 것인가요? 서버 한 대는 보통 초당 1GB 남짓을 내보냅니다.', NULL, NULL, '[]', 'choice', '["사진은 객체 저장소에 두고 CDN 이 내보내게 해, 앱 서버가 사진을 만지지 않게 한다", "올리기 23 TPS 를 버티도록 사진 정보를 담는 DB 를 샤드로 나눈다", "보기 14,000 TPS 를 버티도록 앱 서버를 수백 대로 늘려 사진을 내보낸다", "1년 1.5PB 를 담을 수 있게 앱 서버마다 큰 디스크를 달고, 사진을 여러 서버에 나눠 둔다"]', 0, '초당 28GB 는 서버 한 대가 내보내는 양의 수십 배입니다. 다른 숫자는 평범한 방법으로 됩니다. 23 TPS 는 DB 한 대로도 남고, 14,000 TPS 는 사진이 아니라 작은 정보만 다룬다면 서버 수십 대의 일입니다. 그래서 **사진이 지나가는 길을 서비스에서 떼어 내는 것**이 첫 결정입니다.

숫자를 구하는 까닭은 정확한 값을 맞히려는 것이 아니라 **어느 것이 문제이고 어느 것이 문제가 아닌지** 가르려는 것입니다. 계산을 하고도 결정이 하나도 바뀌지 않았다면 헛계산입니다.

- 앱 서버에 디스크를 달면 서버를 바꿀 때마다 사진을 옮겨야 합니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1955 AND order_index = 3);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1955, 4, '한 시간 동안 설계하는 순서', '한 시간 안에 처음 보는 시스템의 설계를 설명해야 합니다. 무엇을 만들지 정해야 얼마나 올지 어림할 수 있습니다. 이 순서에서는 저장할 것을 정할 때 **어림한 양**을 쓰고, 그림에는 주고받는 것과 저장하는 것이 모두 나타나야 합니다. 어디가 어려운지는 그림을 보고 고릅니다. 약한 곳을 말하는 일은 깊게 본 것까지 넣어 맨 끝에 합니다.', '뒤 단계는 모두 앞 단계의 결과를 재료로 씁니다.', NULL, NULL, '[]', 'order', '["요청 하나가 지나는 길을 전체 그림으로 그린다", "만들 것과 안 만들 것, 늦어도 되는 정도를 정한다", "가장 어려운 두 곳을 골라 깊게 판다", "무엇을 주고받고(API) 무엇을 저장할지 정한다", "초당 요청 수와 저장량을 어림한다", "먼저 무너질 곳과 그때의 모습을 스스로 말한다"]', NULL, '처음의 "안 만들 것" 을 적어 두면 뒤에서 길을 잃지 않습니다. 마지막에 약한 곳을 **스스로** 말하는 단계를 자주 빼먹습니다. 흠이 없는 설계는 없으니, 어디가 약한지 아는 설계와 모르는 설계의 차이가 여기서 납니다.

시간을 나눈다면 조건과 숫자에 10분, API 와 데이터에 10분, 그림에 10분, 깊게 파기에 20분, 흠 찾기에 10분쯤입니다.', '[1, 4, 3, 0, 2, 5]', NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1955 AND order_index = 4);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1955, 5, '어디를 깊게 볼까', '공연 예매 서비스의 전체 그림을 그렸습니다. 공연 목록 보기, 좌석 고르기, 결제, 예매 확인 메일이 있습니다. 인기 공연이 열리면 좌석 2만 개에 30만 명이 한꺼번에 들어옵니다. 남은 시간에 한 곳만 깊게 볼 수 있다면 어디일까요?', '네 곳 가운데 "흔한 방법" 을 그대로 쓰면 큰 사고가 나는 곳은 어디인가요?', NULL, NULL, '[]', 'choice', '["공연 목록 보기. 가장 많은 사람이 가장 자주 여는 화면이라 트래픽이 가장 크다", "예매 확인 메일. 외부 메일 서비스가 멈추면 메일이 사라질 수 있다", "좌석 고르기. 같은 좌석을 여러 사람이 다투고, 틀리면 두 사람에게 팔린다", "결제. 카드사와 통신하는 코드는 언제나 가장 복잡하다"]', 2, '깊게 볼 곳은 "가장 큰 곳" 이 아니라 **흔한 방법이 통하지 않는 곳**입니다. 목록은 모두에게 같은 내용이라 캐시로 끝납니다. 메일은 큐에 넣고 다시 보내면 됩니다. 둘은 한 문장으로 말하고 넘어갑니다.

좌석은 다릅니다. 30만 명이 2만 개를 다투니 거의 모두가 같은 것을 동시에 고치려 하고, 한 번 틀리면 되돌리는 값이 큽니다. 잡아 둔 채 결제하지 않는 사람도 처리해야 합니다.

- 결제도 후보입니다. 하지만 멱등 키와 결과 조회라는 잘 알려진 방법이 있고, 몰리는 양은 좌석을 잡은 사람 수로 이미 줄어 있습니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1955 AND order_index = 5);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1955, 6, '근거가 되는 문장 고르기', '메시지 큐를 넣은 까닭을 설명하려고 합니다. 가장 설득력 있는 설명은 무엇일까요?', '듣는 사람이 "그 조건이 아니었다면?" 하고 물을 수 있는 설명은 어느 것인가요?', NULL, NULL, '[]', 'choice', '["큐를 쓰면 서비스들이 느슨하게 이어져 확장성이 좋아지고, 한 곳에 장애가 나도 전체가 흔들리지 않습니다", "메일은 1분 늦어도 되는데 메일 서버가 하루에 몇 번 멈춥니다. 큐가 없으면 그때마다 주문도 실패합니다", "비슷한 규모의 큰 회사들이 모두 큐를 쓰고 있어서 검증된 구조입니다", "나중에 트래픽이 늘어날 수 있으니 처음부터 큐를 넣어 두는 편이 안전합니다"]', 1, '**우리 조건**(1분 늦어도 됨, 메일 서버가 멈춤)과 **없으면 벌어질 일**(주문도 실패)이 함께 있습니다. 조건이 바뀌면 결론도 바뀐다는 것까지 드러납니다.

- "느슨하게 이어져 확장성이 좋다" 는 어느 시스템에나 붙일 수 있는 말이라 이 시스템의 까닭이 되지 못합니다.
- 큰 회사의 조건은 우리 조건이 아닙니다.
- "나중을 위해" 라면 큐가 없는 동안 무엇을 잃는지, 나중에 넣는 것이 왜 더 어려운지까지 말해야 합니다. 큐를 두면 늦음, 중복, 지켜볼 것이 늘어나는 값을 바로 치릅니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1955 AND order_index = 6);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1955, 7, '설계를 한 문장으로 말하기', '고른 것을 설명할 때는 조건, 고른 것, 치르는 값을 한 문장에 담습니다. 팔로워가 평균 200명인 서비스에서 새 글을 팔로워마다의 목록에 미리 넣어 두기로 했습니다. 빈칸을 채우세요.', '첫 칸은 우리 상황, 둘째 칸은 그래서 얻는 것, 셋째 칸은 그 대신 잃는 것입니다.', NULL, NULL, '[]', 'fill', '["글 하나에 쓰기가 200번 생깁니다", "최신 기술이기", "쓰기보다 읽기가 100배 많기", "읽을 때 한 번만 조회하면 됩니다", "단점은 없습니다"]', NULL, '"**조건 때문에 이것을 골라 이것을 얻고, 대신 이것을 치릅니다**" 라는 모양입니다. 치르는 값을 말하면 자연스럽게 다음 질문이 따라옵니다. "팔로워가 1,000만 명인 사람은요?" 쓰기가 1,000만 번 생기니 그 사람만 다르게 다뤄야 합니다. 좋은 설명은 이렇게 다음에 볼 곳을 스스로 가리킵니다.', '[2, 3, 0]', '{0} 때문에 쓸 때 목록을 미리 만들어 {1}. 대신 {2}.', NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1955 AND order_index = 7);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1955, 8, '숫자를 모를 때', '"하루에 몇 명이 쓰나요?" 라고 물었더니 "글쎄요, 정해 보세요" 라는 답이 돌아왔습니다. 가장 좋은 다음 행동은 무엇일까요?', '설계가 갈리는 것은 정확한 숫자인가요, 자릿수인가요?', NULL, NULL, '[]', 'choice', '["숫자가 정해질 때까지 설계를 시작하지 않고 조사부터 하자고 한다", "하루 1억 명으로 잡고 그에 맞춰 그린다. 크게 잡아 두면 작을 때도 아무 문제가 없다", "숫자와 상관없이 쓸 수 있는 가장 확장성 있는 구조로 그린다", "하루 100만 명으로 잡고 적어 둔다. 10배가 되면 무엇이 달라지는지도 말한다"]', 3, '가정을 **소리 내어 정하고 적어 두면** 앞으로 나아갈 수 있고, 틀렸을 때 어디를 고칠지도 압니다. "10배가 되면 DB 쓰기가 먼저 막힙니다" 까지 말하면 숫자가 달라져도 쓸 수 있는 설계가 됩니다.

- 처음 만드는 서비스는 조사를 해도 숫자가 없는 일이 많습니다. 자릿수만 정하면 시작할 수 있습니다.
- 1억 명으로 잡으면 하루 1만 명일 때도 샤드 수십 개를 돌보는 값을 치릅니다. 크게 만드는 것은 공짜가 아닙니다.
- 숫자가 없는 "확장성 있는 구조" 는 무엇을 포기했는지 말할 수 없는 구조입니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1955 AND order_index = 8);
