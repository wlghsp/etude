-- 세트 1833. 여러 번 실행해도 안전하다 (NOT EXISTS 가드). 원본: scripts/content-gen 의 세트 정의(502~504 는 gen_pilot_sets.py, 그 밖은 new_sets/set1833.py). 새 설치는 02_content_snapshot.sql. docs/specs/spec_pilot_gap_sets.md
INSERT INTO quest_set (id, title, description, sandbox_type, category)
SELECT 1833, '데이터베이스: 인덱스 다음에 오는 질문', '"인덱스가 무엇인가요?" 다음에 오는 질문들입니다. 왜 있는 인덱스를 안 쓰는지, 동시에 사면 어떻게 되는지, 같은 값을 두 번 적어도 되는지 따져 봅니다.', 'quiz', '코딩 인터뷰'
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest_set WHERE id = 1833);
UPDATE quest_set SET display_order = 1035, unit_id = (SELECT id FROM unit WHERE id = 226), icon = '🗃️' WHERE id = 1833;
ALTER TABLE quest_set ADD COLUMN IF NOT EXISTS use_case VARCHAR(255) NULL;
UPDATE quest_set SET use_case = '느린 조회나 재고가 어긋난 일을 만났을 때, 인덱스를 더하자는 말보다 먼저 볼 것을 짚을 수 있어요.' WHERE id = 1833;

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1833, 1, '성과 이름으로 만든 인덱스', '사람 100만 명의 표에 `(성, 이름)` 차례로 묶은 인덱스가 하나 있습니다. 이 인덱스로 **찾을 범위가 좁혀지지 않는** 조회는 무엇인가요?', '성 차례로, 성이 같으면 이름 차례로 적힌 전화번호부를 떠올리세요. 어느 것을 찾을 때 처음부터 끝까지 넘겨야 하나요?', NULL, NULL, '[]', 'choice', '["이름이 \\"민\\" 인 사람", "성이 \\"남궁\\" 인 사람", "성이 \\"남궁\\" 이고 이름이 \\"민\\" 인 사람", "성이 \\"남\\" 으로 시작하는 사람"]', 0, '이름이 "민" 인 사람은 **모든 성 아래에 흩어져** 있습니다. 앞 칸을 모르면 어디를 펼칠지 정할 수 없습니다. 그래서 묶은 인덱스는 칸의 차례가 중요합니다. 다음 질문은 "그럼 (이름, 성) 으로 바꾸면요?" 입니다. 이번에는 성만으로 찾는 사람이 곤란해집니다. 어떤 조회가 많은지 되물을 차례입니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1833 AND order_index = 1);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1833, 2, '있는데도 안 쓴다', '주문 1,000만 건 가운데 절반이 `상태 = 완료` 입니다. `상태` 에 인덱스를 만들었는데, 완료된 주문을 **모두** 가져오는 조회에서 데이터베이스가 인덱스를 쓰지 않습니다. 왜 그럴까요?', '책 뒤의 찾아보기에 쪽 번호가 500개 적힌 낱말이 있습니다. 한 쪽씩 오가며 찾는 것과 책을 처음부터 넘기는 것 가운데 어느 쪽이 빠를까요?', NULL, NULL, '[]', 'choice', '["값이 두세 가지뿐인 칸에는 인덱스를 만들 수가 없어서", "인덱스를 만들기 전에 들어온 주문은 인덱스에 없어서", "조회 결과가 많으면 인덱스가 망가질 수 있어 피하려고", "절반을 하나씩 찾아가느니 표를 쭉 읽는 편이 빨라서"]', 3, '인덱스는 **조금만 골라낼 때** 이득입니다. 찾은 줄마다 표로 되돌아가야 하는데, 그것이 500만 번이면 쭉 읽는 것보다 느립니다. 같은 인덱스라도 0.1% 뿐인 `실패` 를 찾을 때는 씁니다. "인덱스를 걸었는데 안 빨라졌어요" 라는 말을 들으면 얼마나 골라내는지부터 물으세요.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1833 AND order_index = 2);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1833, 3, '마지막 한 개', '재고가 1 입니다. 두 사람이 동시에 삽니다. 프로그램은 재고를 읽고, 0 보다 크면, 1 을 뺀 값을 적습니다. 둘 다 샀습니다. 가장 간단하고 확실하게 고치는 방법은 무엇인가요?', '읽는 것과 적는 것 사이에 틈이 있습니다. 두 일을 데이터베이스가 한 번에 하게 할 수 없을까요?', NULL, NULL, '[]', 'choice', '["적기 직전에 재고를 한 번 더 읽어 0 보다 큰지 확인한다", "프로그램의 결제 함수에 잠금을 걸어 한 명씩 들어가게 한다", "\\"0 보다 크면 1 을 뺀다\\" 를 한 문장으로 시킨다", "재고를 캐시에 올려 읽고 쓰는 틈을 아주 짧게 줄인다"]', 2, '`UPDATE … SET 재고 = 재고 - 1 WHERE 번호 = ? AND 재고 > 0` 은 확인과 빼기가 **한 번에** 일어납니다. 바뀐 줄이 0 이면 늦은 사람입니다. 한 번 더 읽어도 틈은 그대로 있습니다. 프로그램 안의 잠금은 서버가 두 대가 되는 날 뚫립니다. 면접관이 바로 그 질문을 이어서 합니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1833 AND order_index = 3);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1833, 4, '주문에 적은 가격', '상품 표에 가격이 있는데 주문 표에도 가격을 적었습니다. 면접관이 묻습니다. "같은 값을 두 번 적은 것 아닌가요?" 가장 나은 답은 무엇인가요?', '다음 달에 상품 가격이 오르면 지난달 영수증의 금액은 어떻게 되어야 하나요?', NULL, NULL, '[]', 'choice', '["맞습니다. 주문 표의 가격을 지우고 상품 표에서 읽겠습니다", "하나는 지금 값, 하나는 산 때의 값이라 서로 다른 사실입니다", "두 번 적으면 상품 표를 안 읽어도 되니 조회가 더 빨라집니다", "두 값이 다르면 밤마다 상품 표에 맞춰 고쳐 주면 됩니다"]', 1, '값이 같아 보여도 **뜻이 다르면** 중복이 아닙니다. 상품 표에서 읽어 오면 가격을 올리는 날 지난 영수증이 모두 바뀝니다. 가려내는 질문은 하나입니다. "한쪽이 바뀌면 다른 쪽도 바뀌어야 하나?" 배송 주소도 같은 까닭으로 주문에 따로 적습니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1833 AND order_index = 4);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1833, 5, '쿼리는 모두 몇 번', '글 50개를 한 번에 가져온 뒤, 글마다 작성자를 한 번, 댓글 수를 한 번씩 따로 조회합니다. 조회 한 번에 2ms 가 걸립니다. 모두 얼마나 걸리나요?', '글 하나마다 조회가 몇 번 더 나가나요? 거기에 처음 목록 한 번을 더합니다.', NULL, NULL, '[]', 'choice', '["약 200ms", "약 6ms", "약 20ms", "약 100ms"]', 0, '1 + 50 × 2 = 101번, **약 200ms** 입니다. 조회 하나하나는 2ms 라 느린 쿼리 기록에는 **아무것도 남지 않습니다.** 그래서 찾기 어렵습니다. 작성자를 한 번에 모아 가져오고 댓글 수도 한 번에 세면 세 번이면 됩니다. 개발할 때는 글이 3개라 몰랐다가 운영에서 드러납니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1833 AND order_index = 5);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1833, 6, '증상으로 짚기', '증상마다 **가장 먼저 의심할 것**을 고르세요.', '새로고침하면 낫는 것, 어떤 시간에만 멈추는 것, 데이터가 늘수록 서서히 느려지는 것은 까닭이 다릅니다.', NULL, NULL, '[]', 'fill', '["표 전체를 읽는 조회와 늘어난 데이터", "비밀번호가 바뀐 데이터베이스 계정", "읽기용 복제본이 아직 못 따라온 것", "글자 인코딩이 다른 두 표", "다른 긴 작업이 쥐고 있는 잠금"]', NULL, '쓰기는 원본에, 읽기는 복제본에 하면 **복제가 따라오는 사이** 옛 모습이 보입니다. 본인이 쓴 글만 잠시 원본에서 읽게 하면 됩니다. 저장이 가끔 멈추는 것은 저장 자체가 아니라 기다림입니다. 서서히 느려지는 것은 읽는 양이 데이터와 함께 느는 조회입니다.', '[2, 4, 0]', '방금 쓴 글이 안 보이다가 새로고침하면 보인다 → {0}
평소 빠른 저장이 가끔 수십 초씩 멈춘다 → {1}
몇 달에 걸쳐 같은 조회가 조금씩 느려진다 → {2}', NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1833 AND order_index = 6);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1833, 7, '바꾸면 빨라질까요', '면접관이 말합니다. "저희 조회가 느린데, 관계형 말고 NoSQL 로 바꾸면 빨라질까요?" 어떻게 답할까요?', '느린 까닭을 아직 모릅니다. 표 전체를 읽고 있어서 느린 것이라면 옮긴 뒤에는 어떻게 될까요?', NULL, NULL, '[]', 'choice', '["표를 잇는 일이 없어지니 대부분의 조회가 빨라진다고 답한다", "관계형이 더 믿을 만하니 바꾸지 않는 것이 좋다고 답한다", "어떤 조회가 왜 느린지부터 묻고, 바꿀 때 잃는 것도 말한다", "데이터가 1억 건을 넘으면 바꾸고 아니면 그대로 두라고 답한다"]', 2, '원인을 모르고 옮기면 **같은 느림을 새집으로** 가져갑니다. 여러 표를 잇는 조회나 여러 줄을 한꺼번에 고치는 일은 오히려 프로그램이 떠맡게 될 수 있습니다. 이런 질문은 지식보다 덥석 답하는지를 봅니다. "그 전에 하나만 여쭤도 될까요?" 가 좋은 시작입니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1833 AND order_index = 7);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1833, 8, '느린 조회를 고쳐 달라는데', '"화면 하나가 느려요" 라는 말을 들었습니다. **앞에서 알아낸 것으로 다음을 정하는** 차례로 놓으세요.', '무엇이 느린지, 왜 느린지, 고치면 정말 빨라지는지를 따로 확인합니다.', NULL, NULL, '[]', 'order', '["가장 오래 걸린 조회의 실행 계획을 본다", "계획에서 본 까닭에 맞는 고칠 방법을 정한다", "손님이 적은 때에 넣고 며칠 지켜본다", "그 화면이 부르는 조회와 저마다 걸린 시간을 모은다", "운영과 비슷한 양의 데이터에서 앞뒤를 잰다"]', NULL, '"인덱스를 겁니다" 로 시작하는 답이 많습니다. 틀린 말은 아니지만 **무엇에, 왜**가 빠져 있습니다. 데이터가 적은 개발 환경에서는 무엇이든 빨라 보이니, 비슷한 양으로 재 본다는 말이 있으면 해 본 사람으로 들립니다.', '[3, 0, 1, 4, 2]', NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1833 AND order_index = 8);
