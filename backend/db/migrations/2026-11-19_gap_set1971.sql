-- 세트 1971. 여러 번 실행해도 안전하다 (NOT EXISTS 가드). 원본: scripts/content-gen 의 세트 정의(502~504 는 gen_pilot_sets.py, 그 밖은 new_sets/set1971.py). 새 설치는 02_content_snapshot.sql. docs/specs/spec_pilot_gap_sets.md
INSERT INTO quest_set (id, title, description, sandbox_type, category)
SELECT 1971, '얼마나 맞아야 충분할까: 화면마다 다른 약속, 끊겼을 때 멈출까 틀릴까', '모든 것을 언제나 맞게 하려면 느려지고, 끊기면 멈춥니다. 모두 느슨하게 하면 돈이 틀립니다. 이 세트에서는 **화면 하나하나가 지켜야 할 약속**을 말로 적고, 거기에 딱 맞는 세기를 고릅니다.', 'quiz', '시스템 설계'
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest_set WHERE id = 1971);
UPDATE quest_set SET display_order = 0, unit_id = (SELECT id FROM unit WHERE id = 252), icon = '⚖️' WHERE id = 1971;
ALTER TABLE quest_set ADD COLUMN IF NOT EXISTS use_case VARCHAR(255) NULL;
UPDATE quest_set SET use_case = '"강한 일관성이 필요해요" 라는 말을 들었을 때, 어느 화면의 어떤 순간에 필요한지 되물을 수 있어요.' WHERE id = 1971;

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1971, 1, '댓글이 사라졌다 나타났다', '댓글을 읽을 때마다 복제본 세 곳 가운데 아무 곳에나 갑니다. 복제본마다 몇 초씩 늦습니다. 한 사용자가 새로고침할 때마다 **방금 본 댓글이 사라졌다 다시 나타납니다**. 새 댓글이 몇 초 늦는 것 자체는 괜찮습니다. 가장 값싸게 고치는 방법은 무엇일까요?', '사용자가 불편한 것은 늦는 것인가요, 거꾸로 돌아가는 것인가요?', NULL, NULL, '[]', 'choice', '["모든 댓글 읽기를 주 서버로 보낸다. 가장 새로운 값만 읽게 되니 사라지는 일도, 늦는 일도 한꺼번에 없어진다", "복제본의 늦음을 0 으로 만든다. 세 곳이 모두 받은 뒤에 댓글 쓰기를 성공으로 친다", "한 사용자는 늘 같은 복제본에서 읽게 한다. 늦더라도 거꾸로 가지는 않는다", "댓글을 5분 동안 캐시한다. 그동안은 늘 같은 것을 본다"]', 2, '필요한 약속은 "가장 새것" 이 아니라 "**한 번 본 것은 다시 사라지지 않는다**" 입니다. 같은 복제본은 앞으로만 나아가므로 이것으로 충분합니다. 그 복제본이 죽어 옮겨 갈 때는 잠깐 거꾸로 갈 수 있으니, 본 데까지의 번호를 함께 보내 그보다 뒤처진 곳을 피하면 더 단단합니다.

- 주 서버로 모두 보내면 약속보다 훨씬 센 것을 사는 셈이고, 복제본을 둔 까닭이 사라집니다. 방금 결제한 내역이라면 이렇게 합니다.
- 세 곳을 모두 기다리면 한 곳만 느려도 댓글을 쓸 수 없습니다.
- 5분 캐시는 서버마다 다르게 담기면 똑같이 오락가락하고, 자기가 쓴 댓글도 5분 동안 안 보입니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1971 AND order_index = 1);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1971, 2, '프로필과 알림의 앞뒤', '민지가 (1) 준호를 친구에서 끊고 (2) "준호 몰래 파티하자" 라는 글을 올렸습니다. 두 쓰기는 서로 다른 저장소로 갔고, 준호의 화면은 글은 새것을, 친구 목록은 **3초 늦은 것**을 읽었습니다. 준호가 글을 보고 말았습니다. 어떤 약속이 깨졌나요?', '두 값이 저마다 몇 초 늦는 것은 평소에 괜찮았습니다. 이번에는 무엇이 문제였나요?', NULL, NULL, '[]', 'choice', '["글이 너무 빨리 퍼졌다. 모든 새 글을 3초 늦게 보여 주면 된다", "원인보다 결과가 먼저 보였다. 글을 볼 때는 적어도 그 글보다 앞선 친구 목록 변경까지 반영된 것으로 확인해야 한다", "두 값이 같은 순간에 바뀌지 않았다. 서비스의 모든 데이터를 한 저장소에 넣고 한 트랜잭션으로 묶어야만 풀 수 있는 문제다", "준호의 앱이 낡은 화면을 캐시했다. 앱을 다시 켜게 하면 된다"]', 1, '저마다 늦는 것은 괜찮았지만 **앞뒤가 뒤집힌 것**이 문제입니다. 민지에게는 끊기가 글의 까닭이었습니다. 글에 "이 글은 친구 목록 57판 다음에 쓰였다" 를 적어 두고, 볼 사람을 확인할 때 57판보다 낡은 목록이면 새것을 읽어 오게 하면 됩니다.

- 3초를 늦추면 이번 일은 막지만, 다음에 목록이 5초 늦으면 또 샙니다.
- 모두 한 저장소에 넣어도 풀리지만 "풀 수 있는 유일한 길" 은 아닙니다. 필요한 것은 두 값의 앞뒤뿐입니다.

권한이 얽힌 읽기는 낡아서 **더 보여 주는** 쪽이 위험합니다. 이런 곳을 먼저 찾아 두세요.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1971 AND order_index = 2);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1971, 3, '두 데이터 센터 사이가 끊겼다', '서울과 부산의 두 데이터 센터가 서로 통신할 수 없게 되었습니다. 두 곳 모두 멀쩡하고 사용자의 요청도 받고 있습니다. **공연 좌석 예매**와 **공연 후기 쓰기**를 저마다 어떻게 해야 할까요? 주 서버는 서울에 있습니다. 좌석은 번호가 정해져 있고, 한 좌석을 두 사람에게 파는 일은 절대 없어야 합니다.', '끊긴 동안 양쪽이 저마다 받아 두었다가 나중에 합칠 수 있는 것은 어느 쪽인가요?', NULL, NULL, '[]', 'choice', '["예매는 서울에서만 받고 부산에서는 거절한다. 후기는 양쪽에서 받아 두었다가 이어지면 합친다", "둘 다 양쪽에서 받는다. 이어진 뒤에 겹친 좌석은 먼저 산 사람에게 주고 나중 사람에게 돈을 돌려주면 된다", "둘 다 이어질 때까지 멈춘다. 틀린 데이터가 생기는 것보다 낫다", "후기는 서울에서만 받고, 예매는 양쪽에서 받는다"]', 0, '끊긴 동안에는 **거절할지, 틀릴 수 있는 채로 받을지** 를 골라야 합니다. 같은 좌석을 두 곳에서 팔면 합칠 방법이 없으니 한쪽을 멈춥니다. 후기는 두 곳에서 따로 써도 둘 다 남기면 되니 멈출 까닭이 없습니다.

- 겹친 좌석을 환불하면 한 좌석을 두 번 판 것이라 약속을 어깁니다. 조금 넘치게 팔고 바꿔 주는 것이 허용된 항공권이라면 고를 수 있는 방법입니다.
- 둘 다 멈추면 후기처럼 멈출 필요가 없는 것까지 잃습니다.

고르는 단위는 서비스 전체가 아니라 **기능 하나하나**입니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1971 AND order_index = 3);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1971, 4, '끊기지 않은 364일의 값', '끊기는 일은 한 해에 몇 시간뿐입니다. 그런데 "언제나 가장 새 값" 이라는 약속은 끊기지 않은 날에도 값을 치릅니다. 서울과 도쿄 사이의 왕복이 30ms 이고 두 곳이 모두 받아야 쓰기가 성공한다면, 평소에 무엇이 달라질까요?', '쓰기 한 번에 도쿄의 답을 기다려야 합니다.', NULL, NULL, '[]', 'choice', '["달라지지 않는다. 네트워크가 멀쩡한 동안에는 한 곳에만 쓰는 것과 똑같은 시간에 끝나고, 끊겼을 때만 차이가 난다", "쓰기가 두 배로 실패한다. 두 곳에 쓰기 때문이다", "읽기까지 모두 30ms 느려진다. 읽을 때마다 도쿄에 물어야 한다", "모든 쓰기가 30ms 넘게 걸리고, 한 줄을 차례로 고치는 일은 1초에 33번을 넘기 어렵다"]', 3, '쓰기마다 바다를 건너갔다 옵니다. 서로 상관없는 쓰기는 함께 갈 수 있으니 전체 양은 줄지 않지만, **같은 한 줄**을 차례대로 고친다면 1,000 ÷ 30 ≈ 33번이 끝입니다. 인기 상품의 재고 한 줄이 바로 그런 줄입니다.

- 두 곳이 모두 받아 두었다면 읽기는 가까운 곳에서 해도 됩니다. 쓰기에 값을 치르고 읽기를 산 것입니다.

그래서 물을 것은 둘입니다. "끊겼을 때 어떻게 할까?" 와 "**평소에 얼마나 느려져도 될까?**"', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1971 AND order_index = 4);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1971, 5, '약속에 맞는 세기 짝짓기', '아래 세 기능에 충분하면서 가장 값싼 약속을 짝지으세요. 좋아요 수는 잠시 틀리게 보여도 되지만, 누른 것이 없어지면 안 됩니다.', '셋 가운데 하나는 틀리면 돈이 사라지고, 하나는 본인만 신경 쓰고, 하나는 잠시 틀려도 아무도 모릅니다.', NULL, NULL, '[]', 'fill', '["가장 새 값을 확인하고 바꾸기", "내가 바꾼 것은 나에게 바로 보이기", "언젠가 같아지기", "아무 때나 사라져도 되기"]', NULL, '돈은 낡은 잔액을 보고 빼면 0 아래로 내려갑니다. 프로필 사진은 **바꾼 사람**에게 바로 안 보이면 다시 올리지만, 친구가 10초 늦게 보는 것은 아무 문제가 없습니다. 좋아요 수는 잠시 틀려도 되지만 사라지면 안 됩니다.

"사라져도 되기" 는 늦음과 다른 이야기입니다. 일관성(언제 같아지나)과 내구성(남아 있나)은 따로 정합니다.', '[0, 1, 2]', '계좌에서 돈 빼기는 {0}, 내 프로필 사진 바꾸기는 {1}, 영상의 좋아요 수는 {2} 이면 된다.', NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1971 AND order_index = 5);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1971, 6, '겹치게 읽고 썼는데도', '복제본 3곳에 W=2, R=2 로 쓰고 읽습니다. 2 + 2 > 3 이니 안심했습니다. 그런데 두 사람이 거의 동시에 같은 문서를 고치자 한 사람의 수정이 **말없이 사라졌습니다**. 왜일까요?', '두 사람은 저마다 몇 판을 읽고 몇 판을 썼을까요?', NULL, NULL, '[]', 'choice', '["복제본 한 곳이 느려 셋째 답을 기다리지 않았기 때문이다. W 를 3 으로 올려 세 곳을 모두 기다리면 어떤 수정도 사라지지 않는다", "겹침은 새 값을 \\"읽을 수 있게\\" 할 뿐이다. 둘 다 7판을 읽고 저마다 8판을 쓰면 하나가 다른 하나를 덮는다", "복제본이 짝수 번 답했기 때문이다. R 을 3 으로 바꾸면 된다", "네트워크가 끊겼기 때문이다. 이어지면 두 수정이 저절로 합쳐진다"]', 1, '겹치게 읽고 쓰는 약속은 "끝난 쓰기는 다음 읽기에 보인다" 까지입니다. **읽고, 생각하고, 쓰는 사이**에 다른 사람이 쓰는 것은 막아 주지 않습니다. "7판일 때만 8판으로 바꾸기" 를 한 번에 하는 기능(조건부 쓰기)이 따로 필요하고, 못 바꾼 사람은 다시 읽어야 합니다.

- W 를 3 으로 올려도 두 사람이 모두 7판을 읽은 뒤라면 똑같이 덮습니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1971 AND order_index = 6);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1971, 7, '기능 하나의 약속을 정하는 순서', '"쿠폰은 한 사람이 한 번만" 이라는 기능을 여러 데이터 센터에 두려고 합니다. 기술 이름을 고르기 전에, 틀렸을 때의 일부터 적고 거기서 약속을 끌어낸 뒤 값을 확인합니다.', '이름은 약속을 정한 다음에 고르고, 값(느려짐)은 이름을 고른 다음에 셈할 수 있습니다.', NULL, NULL, '[]', 'order', '["그 약속을 지키는 가장 값싼 방법을 고른다", "틀리면 누가 무엇을 잃는지 적는다", "늘어나는 응답 시간과, 끊겼을 때 거절할 요청을 셈해 받아들일 만한지 본다", "지켜야 할 약속을 화면의 말로 적는다. \\"두 번째 누름은 반드시 거절된다\\""]', NULL, '셈해 보니 너무 비싸면 처음으로 돌아가 **약속을 고칩니다**. "가끔 두 번 쓰이면 회사가 부담한다" 로 바꾸는 것이 기술로 막는 것보다 쌀 때가 있습니다. 이것은 개발자 혼자 정할 일이 아니니, 두 값을 나란히 적어 묻습니다.', '[1, 3, 0, 2]', NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1971 AND order_index = 7);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1971, 8, '"강한 일관성으로 해 주세요"', '기획자가 "이 서비스는 중요하니 모두 강한 일관성으로 해 주세요" 라고 합니다. 가장 도움이 되는 대답은 무엇일까요?', '기획자가 정말 걱정하는 것은 무엇일까요?', NULL, NULL, '[]', 'choice', '["\\"알겠습니다\\" 하고 모든 읽기를 주 서버로 보낸다. 느려지면 그때 서버를 늘려서 맞추면 되고, 무엇보다 틀리지 않는 것이 먼저다", "\\"그것은 이론적으로 불가능합니다\\" 라고 설명한다", "\\"요즘은 언젠가 같아지는 방식이 대세입니다\\" 라고 설득한다", "\\"방금 바꾼 것이 안 보이면 곤란한 화면을 셋만 꼽아 주세요\\" 라고 묻는다"]', 3, '"중요하다" 는 말은 약속이 아닙니다. 곤란한 순간을 셋만 꼽으면 대개 결제, 재고, 권한 같은 곳이 나오고, 나머지 스무 개 화면은 몇 초 늦어도 된다는 것을 함께 알게 됩니다. 그 셋에만 값을 치르면 됩니다.

- 모두 주 서버로 보내면 주 서버 하나가 멈출 때 아무것도 안 해도 되는 화면까지 함께 멈춥니다. 사용자가 적은 사내 도구라면 가장 단순하고 좋은 답이기도 합니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1971 AND order_index = 8);
