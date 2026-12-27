-- 세트 1828. 여러 번 실행해도 안전하다 (NOT EXISTS 가드). 원본: scripts/content-gen 의 세트 정의(502~504 는 gen_pilot_sets.py, 그 밖은 new_sets/set1828.py). 새 설치는 02_content_snapshot.sql. docs/specs/spec_pilot_gap_sets.md
INSERT INTO quest_set (id, title, description, sandbox_type, category)
SELECT 1828, '클래스로 나누기: 무엇이 클래스가 되고 규칙은 누가 아나', '"주차장을 클래스로 설계해 보세요" 같은 질문에 답하는 법입니다. 무엇을 클래스로 만들지, 규칙을 어디에 둘지, 언제 나누지 않을지를 까닭과 함께 고릅니다.', 'quiz', '코딩 인터뷰'
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest_set WHERE id = 1828);
UPDATE quest_set SET display_order = 1031, unit_id = (SELECT id FROM unit WHERE id = 225), icon = '🧩' WHERE id = 1828;
ALTER TABLE quest_set ADD COLUMN IF NOT EXISTS use_case VARCHAR(255) NULL;
UPDATE quest_set SET use_case = '새 기능을 넣을 때 고칠 곳이 한 군데로 모이도록 코드를 나누고, 왜 그렇게 나눴는지 설명할 수 있어요.' WHERE id = 1828;

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1828, 1, '무엇부터 물을까', '"주차장 시스템을 클래스로 설계해 주세요." 답에 따라 **클래스를 나누는 방식이 가장 크게 달라지는** 질문은 무엇인가요?', '답이 "예" 일 때와 "아니요" 일 때 그림을 다시 그려야 하는 질문을 찾으세요. 숫자만 바뀌는 질문도 있습니다.', NULL, NULL, '[]', 'choice', '["차 번호판은 모두 몇 글자까지 들어오나요?", "자리는 모두 100개쯤인가요, 200개쯤인가요?", "입구는 건물의 어느 쪽에 만들 예정인가요?", "요일이나 시간마다 요금이 다르고 자주 바뀌나요?"]', 3, '요금이 자주 바뀐다면 **요금 셈을 따로 떼어** 갈아 끼울 수 있어야 합니다. 요금이 없다면 그 클래스는 아예 필요 없습니다. 자리가 100개든 200개든 숫자 하나가 바뀔 뿐입니다. 물을 것이 많을 때는 그림이 바뀌는 질문부터 합니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1828 AND order_index = 1);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1828, 2, '같은 책이 다섯 권', '도서관 대출을 설계합니다. `Book` 에 제목, 지은이, 빌린 사람을 두었습니다. 면접관이 묻습니다. "같은 책이 다섯 권 있고, 그중 한 권을 누가 빌리면요?" 어떻게 고칠까요?', '지은이는 다섯 권이 모두 같습니다. 빌린 사람도 그런가요?', NULL, NULL, '[]', 'choice', '["Book 에 빌린 사람의 목록을 두어 다섯 명까지 담는다", "Book 을 다섯 번 만들고 제목과 지은이를 저마다 적는다", "책의 정보와 실물 한 권을 다른 클래스로 나눈다", "빌린 사람을 지우고 남은 권수만 숫자로 적는다"]', 2, '"책" 이라는 한 낱말에 **두 가지**가 들어 있었습니다. 작품(제목, 지은이)과 책꽂이의 실물 한 권(빌린 사람, 찢어진 곳)입니다. 목록이나 숫자로 두면 "3번 책이 찢어졌다" 를 적을 곳이 없습니다. 영화와 상영 회차, 상품과 재고도 같은 모양입니다. 개수가 여럿이 되는 순간을 물어보면 드러납니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1828 AND order_index = 2);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1828, 3, '누가 알아야 하나', '주차장에서 일마다 맡을 클래스를 고르세요.', '그 일을 하는 데 필요한 것을 이미 가지고 있는 클래스가 맡으면 서로 물어볼 일이 줄어듭니다.', NULL, NULL, '[]', 'fill', '["주차권(Ticket)", "주차장(ParkingLot)", "차(Car)", "요금표(PriceRule)", "자리(Spot)"]', NULL, '빈자리를 고르려면 **모든 자리**를 알아야 하니 주차장입니다. 자리 하나는 옆 자리를 모릅니다. 요금은 바뀌는 까닭이 달라 따로 둡니다. 들어온 시각은 차의 것이 아니라 **이번 한 번의 주차**에 딸린 것이라 주차권에 둡니다. 같은 차가 내일 또 옵니다.', '[1, 3, 0]', '빈자리를 골라 준다 → {0}
2시간 10분이면 얼마인지 셈한다 → {1}
언제 들어와 어느 자리에 있는지 기억한다 → {2}', NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1828 AND order_index = 3);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1828, 4, '하위 클래스를 모두 만들면', '차의 크기가 셋(소, 중, 대), 연료가 둘(기름, 전기), 이용권이 둘(하루, 한 달)입니다. `SmallElectricMonthlyCar` 처럼 조합마다 하위 클래스를 하나씩 만들면 모두 몇 개인가요?', '크기 하나마다 연료가 둘이고, 그 하나마다 또 이용권이 둘입니다. 여기에 연료 하나가 더 생기면 몇 개가 늘까요?', NULL, NULL, '[]', 'choice', '["12개", "3개", "7개", "24개"]', 0, '3 × 2 × 2 로 **12개**입니다. 수소차가 생기면 6개가 한꺼번에 늡니다. 더해지는 것이 아니라 **곱해지기** 때문입니다. 크기, 연료, 이용권을 차가 가진 값으로 두면 수소라는 값 하나가 느는 것으로 끝납니다. "~은 ~이다" 보다 "~은 ~을 가진다" 로 말해 보면 하위 클래스가 필요한지 가늠할 수 있습니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1828 AND order_index = 4);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1828, 5, '같은 사실을 두 곳에', '자리는 `spot.car` 로 차를 알고, 차는 `car.spot` 으로 자리를 압니다. 둘 다 있으면 찾기 편합니다. 어떤 일이 걱정되나요?', '차가 나갈 때 고쳐야 하는 줄을 세어 보세요. 그 가운데 하나를 잊으면요?', NULL, NULL, '[]', 'choice', '["서로를 가리키면 프로그램이 끝나지 않고 계속 돈다", "차와 자리를 모두 찾아야 해서 찾는 시간이 두 배가 된다", "같은 값을 두 번 담아 메모리가 곧 모자라게 된다", "한쪽만 지워지면 나간 차가 자리를 차지한 채 남는다"]', 3, '같은 사실을 두 곳에 적으면 언젠가 **둘이 어긋납니다.** 하나를 진짜로 정하고 다른 쪽은 거기서 찾아내는 것이 먼저입니다. 빠르게 찾으려고 둘 다 두어야 한다면, 고치는 일을 메서드 하나에 모아 밖에서는 따로 바꾸지 못하게 합니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1828 AND order_index = 5);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1828, 6, '에이스는 몇 점인가', '카드 게임을 만듭니다. 어떤 게임에서 에이스는 손에 든 다른 카드에 따라 1점도 되고 11점도 됩니다. 점수 셈은 어디에 두는 것이 좋을까요?', '카드 한 장만 보고 점수를 알 수 있나요? 이 카드로 다른 게임도 만든다면요?', NULL, NULL, '[]', 'choice', '["Card 에 점수를 적어 두고 게임이 읽어 간다", "Card 가 다른 카드들을 모두 알고 스스로 셈한다", "그 게임의 손패가 든 카드를 모두 보고 셈한다", "Deck 이 카드를 나눠 줄 때 점수를 함께 정해 준다"]', 2, '카드는 무늬와 숫자만 압니다. 점수는 **게임의 규칙**이고, 여기서는 손에 든 카드를 모두 봐야 정해집니다. 카드에 점수를 적으면 다른 게임을 만들 때 카드를 고쳐야 합니다. "이 물건만 보고 알 수 있나?" 를 물으면 규칙이 갈 곳이 나옵니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1828 AND order_index = 6);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1828, 7, '아직 하나뿐일 때', '알림을 이메일로 보내는 기능입니다. 지금은 이메일뿐입니다. 지원자가 `Notifier` 라는 틀과 그것을 만드는 공장, 설정 파일까지 그리기 시작했습니다. 더 나은 진행은 무엇인가요?', '문자가 정말 추가된다면 그때 고치는 데 얼마나 걸리나요? 지금 만든 틀이 그때도 맞을까요?', NULL, NULL, '[]', 'choice', '["앞으로 생길 수 있는 알림을 모두 떠올려 틀에 미리 넣는다", "함수 하나로 두고, 둘째가 생기면 나눌 곳을 말해 둔다", "틀을 만들지 말지 면접관에게 정해 달라고 한다", "이메일 보내는 코드를 부르는 곳마다 그대로 적어 둔다"]', 1, '하나뿐일 때 만든 틀은 **짐작**입니다. 문자는 제목이 없고 길이가 짧아 이메일에 맞춘 틀이 안 맞을 수 있습니다. 부르는 곳이 함수 하나만 알게 해 두면 나중에 나누기 쉽습니다. "여기가 나뉠 곳입니다" 라고 말하면 내다본 것도 전해집니다. 부르는 곳마다 적어 두면 그때 모두 찾아 고쳐야 합니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1828 AND order_index = 7);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1828, 8, '설계 질문의 35분', '설계 질문을 받았습니다. 한 일이 **다음 일의 바탕**이 되도록 차례를 놓으세요.', '쓰임새를 모르면 무엇을 클래스로 만들지 모르고, 클래스가 없으면 메서드를 둘 곳이 없습니다.', NULL, NULL, '[]', 'order', '["쓰임새를 적는다 (차가 들어온다, 나간다)", "조건을 하나 바꿔 보고 어디를 고칠지 말한다", "가장 중요한 메서드 하나를 끝까지 쓴다", "쓰임새에 나온 것들을 클래스로 나눈다", "무엇까지 만들지 묻는다 (요금은? 층은 여럿?)", "클래스마다 메서드 이름과 주고받는 값을 적는다"]', NULL, '클래스 그림에서 멈추는 일이 가장 흔합니다. **메서드 하나를 끝까지 써 봐야** 빠진 값이 드러납니다. 마지막에 "전기차 자리가 생기면 여기만 고치면 됩니다" 라고 스스로 확인하면 면접관의 다음 질문을 먼저 답하는 셈입니다.', '[4, 0, 3, 5, 2, 1]', NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1828 AND order_index = 8);
