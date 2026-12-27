-- 세트 1835. 여러 번 실행해도 안전하다 (NOT EXISTS 가드). 원본: scripts/content-gen 의 세트 정의(502~504 는 gen_pilot_sets.py, 그 밖은 new_sets/set1835.py). 새 설치는 02_content_snapshot.sql. docs/specs/spec_pilot_gap_sets.md
INSERT INTO quest_set (id, title, description, sandbox_type, category)
SELECT 1835, '내 프로젝트를 깊이 물을 때', '이력서의 한 줄을 붙잡고 30분을 묻는 면접입니다. 무엇을 고를지, 어떤 차례로 말할지, 숫자와 한계를 물으면 어떻게 답할지 연습합니다.', 'quiz', '코딩 인터뷰'
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest_set WHERE id = 1835);
UPDATE quest_set SET display_order = 1037, unit_id = (SELECT id FROM unit WHERE id = 227), icon = '🔎' WHERE id = 1835;
ALTER TABLE quest_set ADD COLUMN IF NOT EXISTS use_case VARCHAR(255) NULL;
UPDATE quest_set SET use_case = '내가 만든 것을 처음 듣는 사람에게 10분 안에 설명하고, 버틸 수 있는 크기와 약한 곳을 숫자로 말할 수 있어요.' WHERE id = 1835;

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1835, 1, '이력서의 기술 한 줄', '이력서의 기술 칸에 열두 가지를 적었습니다. 그 가운데 메시지 큐 하나는 강의를 보며 **하루** 만져 본 것이 전부입니다. 면접 전에 어떻게 할까요?', '면접관은 적힌 것 가운데 무엇이든 골라 묻습니다. 열한 가지를 잘 답하고 이 하나에서 막히면 나머지 열한 가지는 어떻게 보일까요?', NULL, NULL, '[]', 'choice', '["여러 개를 아는 사람으로 보이도록 그대로 남겨 둔다", "면접 전날 자주 나오는 질문의 답을 외워 둔다", "지우거나, 맛만 본 것이라고 나눠 적는다", "묻는 일이 드문 기술이니 맨 끝으로 옮긴다"]', 2, '적은 것은 **"무엇이든 물어보세요"** 라는 뜻입니다. 하나가 부풀린 것으로 드러나면 다른 줄까지 의심받습니다. 외운 답은 "써 보니 불편한 점은요?" 하나에 막힙니다. 줄마다 어디에 왜 썼고 무엇이 불편했는지 한 문장씩 말해 보고, 안 나오는 줄을 고치세요. 줄이 짧아지면 **내가 자신 있는 것**을 물을 확률이 올라갑니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1835 AND order_index = 1);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1835, 2, '처음 듣는 사람에게 10분', '내 프로젝트를 모르는 사람에게 설명합니다. **앞의 것을 알아야 뒤의 것이 들리는** 차례로 놓으세요.', '왜 만들었는지 모르면 무엇이 어려웠는지도 와닿지 않습니다.', NULL, NULL, '[]', 'order', '["요청 하나가 들어와 나갈 때까지 지나는 곳을 그린다", "그래서 어떻게 되었고 지금이라면 무엇을 바꿀지 말한다", "거기서 고른 방법과 버린 방법, 고른 까닭을 말한다", "그 그림에서 가장 어려웠던 한 곳을 짚는다", "누가 어떤 불편 때문에 쓰는 것인지 한 문장으로 말한다"]', NULL, '기술 이름부터 늘어놓는 설명이 많습니다. 듣는 사람은 **무엇을 하는 물건인지** 모르는 채로 이름만 듣게 됩니다. 요청 하나를 따라가는 그림은 어느 프로젝트에나 통하고, 면접관이 "여기는요?" 하고 짚을 곳을 줍니다.', '[4, 0, 3, 2, 1]', NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1835 AND order_index = 2);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1835, 3, '회사에서 쓰던 거라서요', '"왜 그 데이터베이스를 쓰셨어요?" 사실은 회사에서 원래 쓰던 것이라 고른 적이 없습니다. 어떻게 답할까요?', '고르지 않은 것은 흠이 아닙니다. 쓰면서 알게 된 것은 없나요?', NULL, NULL, '[]', 'choice', '["원래 있던 것이라 하고, 써 보며 안 점을 말한다", "원래 있던 것이라 까닭은 모른다고 짧게 답하고 넘어간다", "다른 것들과 비교해 본 끝에 골랐다고 말해 믿음을 준다", "그 데이터베이스가 가진 좋은 점을 아는 대로 모두 말한다"]', 0, '골랐다고 꾸미면 "무엇과 비교하셨어요?" 에서 무너집니다. 사실대로 말하고 **써 본 사람만 아는 것**을 더하세요. "이미 쓰고 있어 배울 것이 없는 점이 컸고, 글 검색은 약해서 따로 붙였습니다" 정도면 됩니다. 이미 있다는 것도 훌륭한 까닭입니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1835 AND order_index = 3);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1835, 4, '하루 5만 명이면', '"사용자가 하루 5만 명이고 한 사람이 요청을 10번쯤 보냅니다" 라고 했습니다. 면접관이 묻습니다. "가장 바쁠 때는 **초마다 몇 번**쯤이었나요?" 바쁠 때가 평균의 5배라면 어느 것에 가깝나요?', '하루는 86,400초, 어림해 10만 초입니다. 하루 요청 수를 먼저 구하세요.', NULL, NULL, '[]', 'choice', '["초마다 3번", "초마다 300번", "초마다 3,000번", "초마다 30번"]', 3, '하루 50만 번 ÷ 86,400초 ≈ 6번, 바쁠 때 5배면 **약 30번**입니다. 5만 명이라는 말의 느낌보다 훨씬 작습니다. 서버 한 대로도 넉넉할 수 있는 양이라, 여기서 "대용량 트래픽을 다뤘습니다" 라고 하면 면접관이 바로 셈해 봅니다. 내 프로젝트의 이 숫자는 미리 구해 두세요.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1835 AND order_index = 4);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1835, 5, '열 배가 되면', '"사용자가 지금의 열 배가 되면 어디부터 막힐까요?" 가장 바쁠 때 잰 값이 이렇습니다.

```
앱 서버 CPU        30%
DB 연결            100개 가운데 80개 사용
디스크 읽고 쓰기   20%
네트워크           10%
```', '저마다 몇 배까지 버티는지 나눠 보세요. 가장 먼저 100% 에 닿는 것이 답입니다.', NULL, NULL, '[]', 'choice', '["앱 서버의 CPU", "디스크", "DB 연결", "네트워크"]', 2, 'DB 연결은 **1.25배**에서 바닥납니다. CPU 는 3배, 디스크는 5배까지 갑니다. "서버를 늘리면 됩니다" 라고 답하기 쉽지만, 서버를 늘리면 서버마다 연결을 더 열어 **오히려 빨리** 막힙니다. 재 둔 값이 없다면 "무엇을 재서 정하겠다" 고 답하면 됩니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1835 AND order_index = 5);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1835, 6, '제가 맡지 않은 부분', '팀에서 만든 서비스를 설명하는데, 면접관이 다른 사람이 맡은 결제 부분을 자세히 묻습니다. 어떻게 할까요?', '모르는 것을 아는 척하는 것과, 관심이 없는 것처럼 들리는 것 사이에 길이 있습니다.', NULL, NULL, '[]', 'choice', '["맡지 않은 부분이라 알지 못한다고 말하고 다음 질문을 기다린다", "맡은 사람을 밝히고, 내 쪽과 닿는 곳까지 말한다", "결제는 보통 이렇게 만든다고 하며 우리도 그랬을 것이라 말한다", "함께 만든 것이니 내가 맡은 것처럼 설명하고 막히면 잊었다고 한다"]', 1, '내 부분이 **어디서 결제와 만나는지**는 답할 수 있어야 합니다. "주문이 끝나면 결제 쪽에 번호를 넘기고, 답이 없으면 제가 만든 쪽에서 다시 물었습니다" 처럼요. 면접 전에 내 옆 상자가 무엇을 받고 무엇을 돌려주는지만 확인해 두면 충분합니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1835 AND order_index = 6);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1835, 7, '묻는 까닭 읽기', '프로젝트를 물을 때 거의 늘 나오는 질문 셋입니다. **듣고 싶은 것**과 짝을 맞추세요.', '"다시 한다면?" 에 "바꿀 것이 없습니다" 라고 답하면 무엇이 전해지지 않을까요?', NULL, NULL, '[]', 'fill', '["프로젝트가 회사에 벌어 준 돈", "예상과 달랐던 일과 그것을 알아챈 방법", "사용한 도구의 이름과 버전", "지금 보이는 한계와 고칠 차례", "견준 후보와 고를 때 쓴 기준"]', NULL, '셋 모두 **완벽했는지**를 묻는 것이 아닙니다. 한계를 말하면 약점이 드러날까 걱정되지만, 못 보는 쪽이 더 큰 약점입니다. 다만 한계만 늘어놓지 말고 "그래서 가장 먼저 이것을 고치겠다" 까지 말하세요.', '[3, 4, 1]', '"다시 만든다면 무엇을 바꾸시겠어요?" → {0}
"다른 방법은 왜 안 쓰셨어요?" → {1}
"운영하면서 무엇이 깨졌나요?" → {2}', NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1835 AND order_index = 7);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1835, 8, '작은 앱 하나뿐이라', '아직 일해 본 적이 없고, 혼자 만들어 친구 셋이 쓰는 할 일 앱이 가장 큰 프로젝트입니다. 어떻게 준비할까요?', '친구 셋이 쓰는 앱에서도 두 기기에서 같은 할 일을 고치면 무슨 일이 생기나요?', NULL, NULL, '[]', 'choice', '["규모가 작은 것이 드러나지 않게 사용자 수는 말하지 않는다", "강의를 따라 만든 것을 더해 프로젝트의 수를 늘려 둔다", "작은 프로젝트라 말할 것이 없다고 먼저 양해를 구한다", "하나를 골라 실제로 겪은 문제를 끝까지 파고든 이야기를 만든다"]', 3, '깊이는 크기에서 나오지 않습니다. "두 기기에서 동시에 고치면 하나가 사라졌고, 고친 시각을 견주게 바꿨습니다" 한 가지면 **15분을 이야기할 수 있습니다.** 강의를 따라 만든 것 다섯 개는 다섯 번 모두 첫 "왜요?" 에서 끝납니다. 친구가 불편하다고 한 것부터 찾아보세요.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1835 AND order_index = 8);
