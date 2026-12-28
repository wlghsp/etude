-- 세트 1967. 여러 번 실행해도 안전하다 (NOT EXISTS 가드). 원본: scripts/content-gen 의 세트 정의(502~504 는 gen_pilot_sets.py, 그 밖은 new_sets/set1967.py). 새 설치는 02_content_snapshot.sql. docs/specs/spec_pilot_gap_sets.md
INSERT INTO quest_set (id, title, description, sandbox_type, category)
SELECT 1967, '저장소 고르기: 이 데이터에 오는 질문은 무엇인가, 쓰기와 읽기 가운데 어디에 값을 치를까', '"어떤 DB 를 쓸까요?" 에 바로 이름을 대기 전에 물을 것이 있습니다. 이 데이터에는 **어떤 질문**이 1초에 몇 번 오나요? 틀리면 무슨 일이 생기나요?', 'quiz', '시스템 설계'
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest_set WHERE id = 1967);
UPDATE quest_set SET display_order = 0, unit_id = (SELECT id FROM unit WHERE id = 251), icon = '🧺' WHERE id = 1967;
ALTER TABLE quest_set ADD COLUMN IF NOT EXISTS use_case VARCHAR(255) NULL;
UPDATE quest_set SET use_case = '새 기능의 데이터를 어디에 둘지 정할 때 유행이 아니라 질문의 모양을 근거로 말할 수 있어요.' WHERE id = 1967;

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1967, 1, '기본값은 무엇일까', '새로 만드는 예약 서비스입니다. 회원, 가게, 예약, 결제가 서로 얽혀 있고 하루 예약은 5만 건입니다. 앞으로 어떤 화면이 더 생길지는 아직 모릅니다. 첫 저장소로 가장 알맞은 것은 무엇일까요?', '하루 5만 건은 1초에 몇 건인가요? 아직 모르는 질문에 가장 잘 답하는 저장소는 무엇인가요?', NULL, NULL, '[]', 'choice', '["문서 저장소. 예약마다 가게와 회원 정보를 통째로 넣어 두면 앞으로 어떤 화면이 생겨도 한 번에 읽을 수 있다", "열쇠·값 저장소. 가장 빠르니 나중에 트래픽이 늘어도 바꾸지 않아도 된다", "관계형 DB. 얽힌 데이터를 함께 고칠 수 있고 새로운 질문에도 색인을 더해 답할 수 있다", "데이터마다 다른 저장소 네 개. 저마다 가장 알맞은 것을 쓴다"]', 2, '하루 5만 건은 1초에 한 건도 안 됩니다. 양은 문제가 아니고, **함께 맞아야 하는 것**(예약과 결제)과 **아직 모르는 질문**이 문제입니다. 관계형 DB 가 둘 다 가장 잘합니다.

- 예약 안에 가게 정보를 넣어 두면 가게 이름이 바뀔 때 예약 수만 건을 고쳐야 하고, "이 가게의 이번 주 예약" 같은 반대 방향의 질문이 어렵습니다. 언제나 통째로 읽고 쓰는 설문지라면 문서 저장소가 편합니다.
- 열쇠·값 저장소는 열쇠를 아는 질문만 빠릅니다.
- 저장소 네 개는 백업, 장애, 지식이 네 벌입니다. 하나로 안 된다는 숫자가 나온 뒤에 늘립니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1967 AND order_index = 1);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1967, 2, '초당 20만 번의 센서 값', '공장의 센서 20만 개가 1초에 한 번씩 값을 보냅니다. 한 번 적은 값은 고치지 않고, 질문은 거의 모두 "**이 센서의 지난 한 시간**" 입니다. 관계형 표 하나에 넣었더니 색인을 고치느라 쓰기가 밀립니다. 무엇을 보고 저장소를 바꿔야 할까요?', '새 값이 들어올 때마다 흩어진 자리를 고치는 것과 끝에 덧붙이는 것 가운데 무엇이 이 쓰기에 맞나요?', NULL, NULL, '[]', 'choice', '["메모리 저장소. 20만 개의 마지막 값만 들고 있으면 되니 가장 빠르다", "덧붙여 쓰고 센서와 시각 순서로 정리해 두는 저장소. 쓰기는 모아서 하고 질문은 이어진 자리를 읽는다", "검색 엔진. 모든 값에 색인을 만들어 두면 어떤 질문에도 빠르게 답할 수 있어 나중에 화면이 늘어도 안전하다", "같은 관계형 DB 의 읽기 복제본을 늘린다. 부하가 나뉜다"]', 1, '쓰기가 아주 많고, 고치지 않고, 질문이 "한 센서의 이어진 시간" 하나입니다. 덧붙여 쓰는 저장소가 이 모양에 맞고, 센서와 시각으로 정리해 두면 한 시간치 3,600개가 한곳에 붙어 있습니다.

- 마지막 값만 두면 지난 한 시간에 답할 수 없습니다. "지금 온도" 화면이라면 그것으로 충분합니다.
- 모든 값에 색인을 만들면 쓰기가 더 무거워집니다. 지금 막힌 곳이 바로 색인입니다.
- 읽기 복제본도 모든 쓰기를 똑같이 받습니다. 쓰기가 막힌 문제에는 도움이 되지 않습니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1967 AND order_index = 2);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1967, 3, '색인 하나의 값', '주문 표에 1초에 2,000건을 넣습니다. 색인이 네 개 있고, 한 건을 넣을 때마다 표와 색인을 저마다 한 번씩 고칩니다. 질문을 빠르게 하려고 색인을 다섯 개 더 만들면 어떻게 될까요?', '한 건마다 고치는 곳은 표 1 + 색인 수입니다.', NULL, NULL, '[]', 'fill', '["10,000", "8,000", "20,000", "18,000", "실제로 자주 오는 질문에 맞춰", "열마다 하나씩 미리"]', NULL, '2,000 × 5 = **10,000**, 2,000 × 10 = **20,000** 입니다. 새 질문을 빠르게 하려다 모든 쓰기가 두 배로 무거워졌습니다. 색인은 읽기를 위해 **쓰기 때마다 치르는 값**입니다. 쓰지 않는 색인을 찾아 지우는 것도 성능 작업입니다.', '[0, 2, 4]', '지금은 1초에 2,000 × (1 + 4) = {0} 곳을, 색인 다섯 개를 더하면 {1} 곳을 고친다. 그래서 색인은 {2} 만든다.', NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1967 AND order_index = 3);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1967, 4, '없는 것을 찾을 때 더 느리다', '덧붙여 쓰는 저장소는 데이터를 여러 파일로 나눠 두고, 찾을 때 새 파일부터 차례로 봅니다. 이 저장소에 "이미 가입한 이메일인가?" 를 물었더니, **있는** 이메일보다 **없는** 이메일을 찾을 때 훨씬 느렸습니다. 왜이고, 어떻게 할까요?', '열 개의 파일에서 없는 것을 찾을 때 몇 개까지 봐야 "없다" 고 말할 수 있을까요?', NULL, NULL, '[]', 'choice', '["없는 이메일은 길이가 제각각이라 견주는 데 오래 걸린다. 이메일을 같은 길이의 값으로 바꿔 저장하면 있는 것과 똑같이 빨라진다", "없는 이메일은 캐시에 남지 않는다. 캐시의 크기를 두 배로 늘린다", "파일이 너무 작게 나뉘었다. 파일을 합치지 말고 그대로 두되 디스크를 바꾼다", "있는 것은 찾으면 멈추지만 없는 것은 모든 파일을 본다. 파일마다 \\"확실히 없음\\" 을 메모리에서 알려 주는 작은 요약을 둔다"]', 3, '있는 것은 어느 파일에서든 만나면 끝나지만, 없다고 말하려면 **마지막 파일까지** 봐야 합니다. 그래서 파일마다 블룸 필터라는 요약을 메모리에 둡니다. "없다" 고 하면 정말 없으니 그 파일은 열지 않습니다. "있을지도 모른다" 고 할 때만 열어 봅니다.

- 길이가 짧아져도 봐야 하는 파일의 수는 그대로입니다.
- 처음 보는 이메일은 캐시가 아무리 커도 들어 있을 수 없습니다.
- 파일을 합치는 것은 도움이 됩니다. 합치지 않는다는 쪽이 거꾸로입니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1967 AND order_index = 4);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1967, 5, '순서대로 물을 일이 있을까', '열쇠로 하나를 찾는 일만 하던 저장소에 "**가격이 1만 원에서 2만 원 사이인 상품을 싼 순서로 20개**" 라는 질문이 새로 생겼습니다. 이 저장소는 상품 번호의 해시로 값을 흩어 두었고, 상품 번호로만 찾을 수 있습니다. 무슨 일이 생길까요?', '가격이 적힌 순서대로 놓인 곳이 이 저장소 어디에 있나요?', NULL, NULL, '[]', 'choice', '["상품 번호로 하나씩 찾는 속도가 아주 빠르므로, 이 질문도 저장소가 알아서 비슷한 속도로 답한다", "해시를 다시 계산하면 값이 가까운 것끼리 모이므로 한 번만 정리하면 된다", "모든 상품을 읽어 걸러야 한다. 가격 순서로 정렬해 둔 색인이나 다른 저장소가 따로 필요하다", "상품이 많아질수록 해시가 겹쳐 틀린 상품이 섞여 나온다"]', 2, '이 저장소가 아는 것은 "이 번호는 어디 있나" 뿐이고, 가격 순서는 **어디에도 적혀 있지 않습니다**. 해시로 흩어 두었으니 번호의 순서조차 남아 있지 않습니다. 하나 찾기와 고르게 나누기에는 좋지만 "사이에 있는 것", "순서대로" 에는 답할 수 없습니다. 가격으로 정렬해 둔 색인은 1만 원 자리를 찾아 거기서부터 20개를 이어 읽습니다.

- 저장소는 어떤 열쇠가 가격 범위에 드는지 알지 못하니 모두 읽어 봐야 합니다. 상품이 500개라면 다 읽는 편이 가장 간단합니다.
- 해시를 다시 계산해도 가까운 값은 여전히 흩어집니다.
- 겹친 해시는 진짜 열쇠를 견줘 가려내므로 틀린 답이 나오지는 않습니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1967 AND order_index = 5);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1967, 6, '저장소를 하나 더 늘리기 전에', '상품 이름 검색이 0.3초로 조금 느립니다. 상품은 3만 개이고 검색은 1초에 5번입니다. 팀에 검색 엔진을 다뤄 본 사람은 없습니다. 한 동료가 "검색이니까 검색 엔진을 들이자" 고 합니다. 먼저 해 볼 것은 무엇일까요?', '저장소가 둘이 되면 상품 이름을 고칠 때마다 무엇을 더 해야 하나요?', NULL, NULL, '[]', 'choice', '["검색 엔진을 들이고 상품을 양쪽에 저장한다. 처음부터 제대로 된 도구를 써야 나중에 옮기는 고생을 하지 않는다", "지금 DB 의 전문 색인으로 충분한지 재 본다. 안 되는 것이 무엇인지 적어 두고, 그것이 꼭 필요할 때 들인다", "상품 이름을 모두 앱 메모리에 올리고, 서버마다 하루에 한 번 새로 읽는다", "검색 결과를 하루 동안 캐시해 두 번째부터 빠르게 보여 준다"]', 1, '3만 개에 1초 5번은 지금 DB 의 전문 색인이 충분히 감당할 만한 크기입니다. 저장소를 하나 더 들이면 **두 곳을 맞추는 일**, 백업, 감시, 밤에 깨어날 이유가 함께 늘어납니다. 오타 교정이나 비슷한 말 찾기처럼 지금 것으로 정말 안 되는 일이 생기면 그때 값을 치릅니다.

- 지금 0.3초를 줄이려고 두 벌을 맞추는 평생의 일을 사게 됩니다. 상품이 수천만 개이고 검색이 매출의 대부분이라면 맞는 선택입니다.
- 메모리에 올리는 방법도 이 크기면 되지만, 새 상품이 하루 동안 보이지 않습니다.
- 검색어는 제각각이라 처음 오는 검색어가 많고, 그것은 여전히 느립니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1967 AND order_index = 6);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1967, 7, '한 서비스 안의 네 가지 데이터', '쇼핑몰의 데이터 네 가지에 저장소를 짝지으려고 합니다. ㉠ 로그인 세션(30분이면 사라져도 됨, 요청마다 읽음) ㉡ 주문과 재고(함께 맞아야 함) ㉢ 상품 사진 ㉣ 지난 5년의 클릭 기록(한 달에 몇 번, 수십억 줄을 훑어 통계). 가장 알맞은 짝은 무엇일까요?', '저마다 "잃으면 어떻게 되나, 한 번에 얼마나 읽나" 를 물어보세요.', NULL, NULL, '[]', 'choice', '["㉠ 메모리 저장소, ㉡ 관계형 DB, ㉢ 객체 저장소, ㉣ 열 단위로 눌러 담는 분석용 저장소", "㉠ 관계형 DB, ㉡ 메모리 저장소, ㉢ 관계형 DB, ㉣ 객체 저장소의 파일과 분석용 엔진", "㉠ 메모리 저장소, ㉡ 관계형 DB, ㉢ 메모리 저장소, ㉣ 주문과 같은 관계형 DB 의 큰 표", "㉠ 객체 저장소, ㉡ 분석용 저장소, ㉢ 객체 저장소, ㉣ 주문과 재고가 있는 관계형 DB 의 큰 표"]', 0, '- ㉠ 은 자주 읽고 잃어도 다시 로그인하면 되니 메모리에, 저절로 사라지는 시간과 함께 둡니다.
- ㉡ 은 주문이 생기고 재고가 줄어드는 일이 함께 되거나 함께 안 되어야 합니다.
- ㉢ 은 크고, 고치지 않고, 통째로 읽습니다.
- ㉣ 은 한 번에 수십억 줄에서 열 몇 개만 봅니다. 열끼리 모아 저장하면 필요한 열만 읽고, 비슷한 값이 모여 잘 눌립니다.

㉣ 을 주문 DB 에 두면 통계를 내는 동안 주문이 느려집니다. 데이터가 작을 때는 한곳에 두어도 되지만, **서로 다른 부하가 서로를 해치기 시작하면** 나눌 때입니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1967 AND order_index = 7);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1967, 8, '저장소를 고르는 순서', '채팅 기능을 새로 넣으면서 저장소를 고릅니다. 후보를 떠올리기 전에 이 데이터에 오는 질문과 양을 적고, 후보를 견준 뒤, 가장 무거운 질문을 진짜 크기의 데이터로 재 봅니다.', '재 보는 것은 후보를 줄인 다음입니다. 되돌릴 길은 모든 것을 옮기기 전에 정해 둡니다.', NULL, NULL, '[]', 'order', '["쓰는 도중 바꿔야 할 때를 대비해 되돌릴 방법을 정하고 작은 방부터 옮긴다", "1년 뒤의 크기만큼 넣고 가장 무거운 질문을 재 본다", "잃어도 되는지, 틀려도 되는지와 1초에 몇 번 오는지를 붙인다", "화면마다 이 데이터에 묻는 질문을 적는다", "지금 쓰는 저장소를 포함해 두세 개로 후보를 줄인다"]', NULL, '후보에 **지금 쓰는 저장소**를 꼭 넣으세요. 이미 백업과 감시가 있고 팀이 압니다. 새것이 이기려면 그만큼을 넘어서야 합니다.

재 볼 때는 빈 표가 아니라 1년 뒤의 크기로 재야 합니다. 거의 모든 저장소는 데이터가 메모리에 다 들어가는 동안에는 빠릅니다.', '[3, 2, 4, 1, 0]', NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1967 AND order_index = 8);
