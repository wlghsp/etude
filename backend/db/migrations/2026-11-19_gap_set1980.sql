-- 세트 1980. 여러 번 실행해도 안전하다 (NOT EXISTS 가드). 원본: scripts/content-gen 의 세트 정의(502~504 는 gen_pilot_sets.py, 그 밖은 new_sets/set1980.py). 새 설치는 02_content_snapshot.sql. docs/specs/spec_pilot_gap_sets.md
INSERT INTO quest_set (id, title, description, sandbox_type, category)
SELECT 1980, '서비스를 나눌까, 나눈다면 어디서: 까닭 찾기, 경계 긋기, 함께 쓰는 표 떼어 놓기', '한 덩어리의 앱을 여러 서비스로 나누면 **함수 호출이 네트워크 호출**이 됩니다. 느려지고, 실패하고, 반만 끝납니다. 그 값을 치르고 무엇을 얻는지 말할 수 있을 때 나눕니다.', 'quiz', '시스템 설계'
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest_set WHERE id = 1980);
UPDATE quest_set SET display_order = 0, unit_id = (SELECT id FROM unit WHERE id = 255), icon = '✂️' WHERE id = 1980;
ALTER TABLE quest_set ADD COLUMN IF NOT EXISTS use_case VARCHAR(255) NULL;
UPDATE quest_set SET use_case = '"마이크로서비스로 가야 하나요?" 라는 질문에 유행이 아니라 우리 팀의 불편을 근거로 답할 수 있어요.' WHERE id = 1980;

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1980, 1, '나눌 까닭이 되는 불편', '개발자 6명이 한 덩어리의 쇼핑몰 앱을 만듭니다. 다음 불편 가운데 서비스를 나누는 것이 **직접** 풀어 주는 것은 무엇일까요?', '나누면 저마다 따로 할 수 있게 되는 것은 무엇인가요?', NULL, NULL, '[]', 'choice', '["코드가 뒤엉켜 어디를 고쳐야 할지 찾기 어렵다. 저장소를 여러 개로 나누면 뒤엉킨 코드도 함께 풀린다", "DB 쿼리 하나가 색인을 쓰지 못해 3초가 걸린다", "테스트가 없어 배포할 때마다 무섭다", "사진 변환이 CPU 를 다 써서 주문까지 느려진다. 변환에만 서버를 더 주고 싶다"]', 3, '사진 변환과 주문은 **필요한 자원과 늘어나는 때**가 다릅니다. 따로 돌리면 변환이 아무리 바빠도 주문의 CPU 를 뺏지 않고, 변환 서버만 늘릴 수 있습니다. 전체를 잘게 나눌 필요도 없이 이것 하나만 떼면 됩니다.

- 뒤엉킨 코드를 그대로 나누면 뒤엉킨 **네트워크 호출**이 됩니다. 먼저 한 덩어리 안에서 폴더와 함수의 경계를 정리합니다.
- 느린 쿼리는 어디에 있어도 느립니다.
- 테스트가 없으면 서비스가 늘어날수록 더 무섭습니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1980 AND order_index = 1);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1980, 2, '다섯 번 거치는 요청', '화면 하나를 만들려고 서비스 다섯 개를 **차례로** 부르게 나눴습니다. 저마다 99.9% 의 시간 동안 멀쩡하고, 한 번 부를 때 20ms 가 걸립니다. 고장은 서로 상관없이 난다고 합시다.', '다섯 개가 모두 멀쩡해야 화면이 나옵니다. 0.999 를 다섯 번 곱하면 0.1% 가 약 다섯 번 빠집니다.', NULL, NULL, '[]', 'fill', '["99.5%", "99.9%", "216분", "86분", "100ms", "20ms"]', NULL, '0.999⁵ ≈ **99.5%** 입니다. 한 달 43,200분의 0.1% 는 43분, 0.5% 는 **216분**입니다. 20 × 5 = **100ms** 도 더해집니다. 나누면서 이 값을 줄이려면 차례로 부르지 말고 함께 부르거나, 없어도 되는 것(추천)은 실패해도 화면이 나오게 만듭니다.', '[0, 2, 4]', '화면이 멀쩡한 시간은 약 {0}, 한 달(30일)에 멈추는 시간은 43분에서 약 {1} 으로 늘고, 부르는 데만 {2} 가 든다.', NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1980 AND order_index = 2);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1980, 3, '어디서 자를까', '주문 기능을 고칠 때마다 함께 고치게 되는 것을 한 해 동안의 커밋에서 세어 보니 이렇습니다. 주문과 할인 계산 80번, 주문과 회원 3번, 주문과 상품 검색 1번. 서비스를 둘로 나눈다면 가장 나쁜 경계는 어디일까요?', '함께 바뀌는 것이 서로 다른 서비스에 있으면 배포를 어떻게 해야 하나요?', NULL, NULL, '[]', 'choice', '["주문과 상품 검색 사이. 손님은 언제나 검색하고 나서 주문하니 둘은 가장 가까운 사이이고 함께 두어야 한다", "주문과 할인 계산 사이", "주문과 회원 사이", "셋 모두 똑같이 나쁘다"]', 1, '한 해에 80번 함께 바뀌는 둘을 나누면, 80번을 **두 서비스를 맞춰 배포**해야 합니다. 형식을 맞추고 순서를 지키는 일이 모두 따라옵니다. 경계는 "함께 바뀌는 것은 안에, 따로 바뀌는 것은 밖에" 가 되도록 긋습니다.

- 손님이 잇달아 쓰는 것과 코드가 함께 바뀌는 것은 다릅니다. 검색은 한 해에 한 번만 함께 바뀌었으니 떼기에 가장 좋은 자리입니다.

그림보다 **커밋 기록**이 경계를 더 잘 압니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1980 AND order_index = 3);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1980, 4, '서비스는 둘, 표는 하나', '주문 서비스와 정산 서비스로 나눴지만 둘 다 같은 `orders` 표를 직접 읽고 씁니다. 주문 팀이 열 이름을 바꾸자 정산이 밤에 멈췄습니다. 이 구조의 문제를 가장 잘 말한 것은 무엇일까요?', '주문 팀이 표를 고치기 전에 누구에게 물어봐야 하나요? 코드만 보고 알 수 있을까요?', NULL, NULL, '[]', 'choice', '["표의 모양이 두 서비스 사이의 약속이 되어 버렸다. 주인을 하나로 정하고 다른 쪽은 API 나 이벤트로 받게 한다", "열 이름을 바꾼 것이 잘못이다. 한 번 정한 이름은 절대 바꾸지 않기로 약속하고 문서로 남기면 이 구조로도 아무 문제가 없다", "DB 가 한 대라서 생긴 문제다. 복제본을 만들어 정산이 복제본을 읽게 하면 된다", "서비스가 너무 적다. 표마다 서비스를 하나씩 만든다"]', 0, '배포는 따로 하지만 **표를 통해 묶여 있습니다**. 나눈 값(네트워크, 두 번의 배포)은 치르고 얻은 것(따로 바꾸기)은 없습니다. 주인만 표를 고치고, 다른 쪽은 약속된 모양으로 받아 갑니다. 주인은 표를 마음대로 바꾸고 약속한 모양만 지키면 됩니다.

- 이름을 영원히 못 바꾸는 것 자체가 묶여 있다는 뜻입니다.
- 복제본을 읽어도 열 이름은 똑같이 바뀝니다. 정산의 무거운 읽기가 주문을 느리게 하는 문제라면 복제본이 답입니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1980 AND order_index = 4);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1980, 5, '조금씩 떼어 내기', '한 덩어리 앱에서 알림 기능을 새 서비스로 떼어 냅니다. 한 번에 바꾸지 않고, 언제든 옛것으로 돌아갈 수 있어야 합니다. 요청이 어디로 갈지 고르는 자리를 먼저 만들고, 새 서비스는 손님에게 보이기 전에 옛것과 결과를 견줍니다.', '옛 코드를 지우는 것은 돌아갈 일이 없어진 다음입니다.', NULL, NULL, '[]', 'order', '["알림 요청의 1%, 10%, 100% 를 새 서비스의 답으로 바꾼다", "한 달을 지켜본 뒤 옛 코드와 옛 표를 지운다", "앱 앞에 길을 고르는 층을 두고, 모두 옛 앱으로 보낸다", "같은 요청을 새 서비스에도 보내 답을 견주되 손님에게는 옛 답을 준다", "알림 기능을 새 서비스로 만들어 배포한다"]', NULL, '길을 고르는 층이 처음에 있어야 나머지를 **배포 없이** 바꿀 수 있습니다. 견주기 단계에서 새 서비스가 진짜 알림을 함께 보내지 않게 하는 것을 잊지 마세요. 손님이 두 번 받습니다.

마지막 단계를 미루는 팀이 많습니다. 옛 코드가 남아 있으면 다음 사람이 양쪽을 모두 고치게 됩니다.', '[2, 4, 3, 0, 1]', NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1980 AND order_index = 5);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1980, 6, '주문할 때 회원의 등급이 필요하다', '주문 서비스가 주문마다 회원 서비스에 등급을 물어봅니다. 회원 서비스가 10분 멈추자 **주문도 10분 멈췄습니다**. 등급은 한 달에 한 번 바뀌고, 하루쯤 옛 등급으로 할인해도 회사는 괜찮다고 합니다. 어떻게 할까요?', '주문하는 바로 그 순간에 물어야만 알 수 있는 것인가요?', NULL, NULL, '[]', 'choice', '["두 서비스를 다시 하나로 합친다. 한 서비스가 다른 서비스의 정보를 필요로 한다는 것은 처음부터 나누지 말았어야 했다는 뜻이다", "회원 서비스를 세 배로 늘려 절대 멈추지 않게 한다", "회원 서비스가 등급이 바뀔 때 알리고, 주문 서비스가 사본을 둔다", "등급을 못 받으면 주문을 큐에 넣고 회원 서비스가 돌아온 뒤에 받는다"]', 2, '드물게 바뀌고 조금 낡아도 되는 정보는 **미리 받아 둡니다**. 주문하는 순간에는 자기 DB 만 봅니다. 회원 서비스가 멈춰도 주문은 어제의 등급으로 계속됩니다.

- 정보를 주고받는 것은 자연스러운 일입니다. 바뀔 때마다 늘 함께 고쳐야 한다면 그때 합치는 것을 생각합니다.
- 세 배로 늘려도 배포 실수는 세 대를 함께 멈춥니다.
- 큐에 넣으면 손님은 할인된 값을 모른 채 기다립니다. 등급이 꼭 최신이어야 하는 일(탈퇴한 회원 막기)이라면 이 방법이나 직접 묻기가 필요합니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1980 AND order_index = 6);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1980, 7, '6명이 서비스 30개', '개발자 6명이 서비스 30개를 돌봅니다. 기능 하나를 내려면 평균 4개를 함께 고치고, 밤 당번은 처음 보는 서비스의 경보를 받습니다. 서비스마다 요청은 1초에 5건쯤입니다. 어떻게 하는 것이 좋을까요?', '30개로 나눠서 지금 얻고 있는 것은 무엇인가요?', NULL, NULL, '[]', 'choice', '["서비스마다 문서를 쓰고 주인을 한 명씩 정한다. 한 사람이 다섯 개씩 맡으면 되니 나눠 놓은 구조는 그대로 두는 편이 앞으로의 성장에 좋다", "늘 함께 고치는 것끼리 묶어 몇 개로 합친다. 따로 늘려야 하거나 따로 배포해야 하는 것만 남긴다", "서비스마다 서버를 두 대로 늘려 경보가 덜 오게 한다", "서비스를 더 잘게 나눠 하나하나를 단순하게 만든다"]', 1, '함께 고치고, 부하도 작고, 팀도 하나라면 나눠서 얻는 것이 없습니다. 값(네트워크, 배포 30개, 경보 30벌)만 내고 있습니다. **합치는 것도 설계**입니다.

- 한 사람이 다섯 개를 맡아도 기능 하나에 네 개를 고치는 일은 그대로이고, 그 사람이 쉬는 날이 문제가 됩니다. 개발자가 100명이고 팀마다 자기 서비스가 있다면 알맞은 방법입니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1980 AND order_index = 7);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1980, 8, '두 서비스에 함께 쓰고 싶다', '나누고 보니 "주문을 적고 재고를 줄이는" 일이 두 서비스에 걸치게 되었습니다. 예전에는 한 트랜잭션이었습니다. 하루 주문은 2,000건이고, 재고가 0 아래로 내려가면 안 되며, 두 기능은 같은 팀이 만듭니다. 가장 먼저 생각할 것은 무엇일까요?', '여러 단계로 나눠 되돌리는 구조를 만드는 값과, 다시 한곳에 두는 값을 견줘 보세요.', NULL, NULL, '[]', 'choice', '["주문과 재고를 다시 한 서비스와 한 DB 에 두어 트랜잭션을 되찾는다", "두 단계로 나누고 실패하면 되돌리는 흐름을 만든다. 서비스를 나눈 이상 되돌리기는 반드시 갖춰야 하는 기본이라 다른 선택은 없다", "재고가 가끔 0 아래로 내려가도 그냥 둔다", "두 서비스가 같은 DB 에 직접 쓰게 한다"]', 0, '한 번에 되거나 안 되어야 하는 일이 경계를 넘는다면, **경계가 잘못 그어졌다는 신호**일 때가 많습니다. 같은 팀이고 양도 작으니 합치는 값이 거의 없습니다.

- 되돌리는 흐름은 재고가 다른 회사의 창고이거나, 팀과 규모 때문에 꼭 나눠야 할 때 씁니다. 그 값(중간 상태, 되돌리기, 재시도)을 하루 2,000건에 치르지는 않습니다.
- 같은 DB 에 써도 서비스가 둘이면 연결도 트랜잭션도 따로라 한 번에 되거나 안 되게 할 수 없습니다. 앞에서 본 "서비스는 둘, 표는 하나" 의 불편만 얻습니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1980 AND order_index = 8);
