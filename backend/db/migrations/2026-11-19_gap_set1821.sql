-- 세트 1821. 여러 번 실행해도 안전하다 (NOT EXISTS 가드). 원본: scripts/content-gen 의 세트 정의(502~504 는 gen_pilot_sets.py, 그 밖은 new_sets/set1821.py). 새 설치는 02_content_snapshot.sql. docs/specs/spec_pilot_gap_sets.md
INSERT INTO quest_set (id, title, description, sandbox_type, category)
SELECT 1821, '행동 인터뷰 질문 읽기: 정말 묻는 것과 2분 답의 뼈대', '"갈등을 겪은 적이 있나요?" 같은 질문이 무엇을 보려는 것인지 읽고, 상황과 맡은 일, 한 행동, 결과로 2분 안에 답하는 뼈대를 익힙니다.', 'quiz', '코딩 인터뷰'
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest_set WHERE id = 1821);
UPDATE quest_set SET display_order = 1021, unit_id = (SELECT id FROM unit WHERE id = 223), icon = '🗣️' WHERE id = 1821;
ALTER TABLE quest_set ADD COLUMN IF NOT EXISTS use_case VARCHAR(255) NULL;
UPDATE quest_set SET use_case = '경험을 묻는 질문에 떠오르는 대로 말하지 않고, 듣는 사람이 궁금한 것부터 2분 안에 답할 수 있어요. 연말 평가나 장애 보고를 쓸 때도 같은 뼈대가 통해요.' WHERE id = 1821;

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1821, 1, '갈등을 묻는 까닭', '면접관이 묻습니다. "동료와 의견이 크게 달랐던 적이 있나요? 어떻게 하셨어요?" 이 질문으로 가장 알고 싶은 것은 무엇인가요?', '의견이 다른 일은 어느 팀에나 있습니다. 면접관이 함께 일하게 된다면 무엇이 걱정될까요?', NULL, NULL, '[]', 'choice', '["의견이 달라도 일을 앞으로 보내는 방법", "지금까지 동료와 크게 다툰 적이 한 번도 없는지", "논쟁에서 이길 만큼 기술을 잘 아는지", "그 동료가 정말로 틀린 말을 했는지"]', 0, '누가 맞았는지는 면접관이 확인할 수도 없고 궁금하지도 않습니다. 의견이 갈렸을 때 상대의 말을 듣고, 견줄 기준을 찾고, 결정한 뒤 함께 움직이는지를 봅니다. "다툰 적이 없어요" 는 좋은 사람이라는 뜻이 아니라 **볼 것이 없다**는 뜻이 됩니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1821 AND order_index = 1);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1821, 2, '왜 지난 일을 묻나', '"장애가 나면 어떻게 하시겠어요?" 보다 "**최근에 겪은** 장애 이야기를 해 주세요" 라고 묻는 면접관이 많습니다. 지난 일을 물으면 무엇이 좋을까요?', '두 질문에 모두 "로그부터 보고 침착하게 나눠 봅니다" 라고 답했다면, 어느 쪽에 다음 질문을 던질 수 있나요?', NULL, NULL, '[]', 'choice', '["앞으로의 일보다 말하기 쉬워 긴장이 풀린다", "지난 직장의 시스템 구조를 자세히 알 수 있다", "답이 정해져 있어 지원자끼리 점수를 매기기 쉽다", "실제로 한 일이라 이어서 파고들 수 있다"]', 3, '"어떻게 하시겠어요" 에는 누구나 모범 답을 말할 수 있습니다. 실제 일이라면 "그때 로그의 무엇을 보셨어요?" 하고 이어 물을 수 있고, 정말 한 사람은 막히지 않습니다. 그러니 준비할 것은 모범 답이 아니라 **내가 한 일의 자세한 기억**입니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1821 AND order_index = 2);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1821, 3, '질문을 바꿔 듣기', '질문마다 면접관이 듣고 싶은 것이 따로 있습니다. 짝을 맞추세요.', '실패 이야기에서 실패만 듣고 끝나면 무엇이 빠졌을까요? 마감이 급할 때 모두 할 수는 없습니다.', NULL, NULL, '[]', 'fill', '["무엇을 포기할지 정하고 알린 방법", "그 뒤로 달라진 내 행동", "문제를 먼저 알아채고 움직인 까닭", "밤을 새워 모두 끝낸 끈기", "실수를 한 번도 하지 않은 꼼꼼함"]', NULL, '실패 질문은 실패의 크기가 아니라 **그 뒤**를 묻습니다. 마감 질문에 "밤새워 다 했어요" 라고 답하면, 일이 넘칠 때 알리지 않고 혼자 버티는 사람으로 들릴 수 있습니다. 무엇을 뺄지 정하고 언제 누구에게 말했는지가 답입니다.', '[1, 0, 2]', '"실패한 경험을 들려주세요" → {0}
"마감이 도저히 안 맞았던 적은요?" → {1}
"시키지 않았는데 한 일이 있나요?" → {2}', NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1821 AND order_index = 3);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1821, 4, '2분 답의 차례', '"가장 어려웠던 문제를 들려주세요" 에 대한 답이 다섯 조각으로 나뉘어 있습니다. **듣는 사람이 되묻지 않아도 되는 차례**로 놓으세요.', '어떤 일이 있었고, 그 가운데 내가 맡은 것은 무엇이고, 무엇을 했고, 어떻게 되었나요? 그다음에 달라진 것이 옵니다.', NULL, NULL, '[]', 'order', '["저는 금요일까지 원인을 찾아 고치는 일을 맡았습니다", "느린 쿼리를 모아 보고 인덱스를 하나 더했습니다. 되돌릴 방법도 적어 두었습니다", "결제 화면이 저녁마다 느려져 문의가 쏟아졌습니다", "그 뒤로는 새 쿼리를 올리기 전에 실행 계획부터 봅니다", "응답이 2초에서 0.3초로 줄고 문의가 멈췄습니다"]', NULL, '**상황 → 맡은 일 → 한 행동 → 결과**, 그리고 배운 것입니다. 영어 첫 글자를 따서 STAR 라고 부릅니다. 상황 없이 행동부터 말하면 왜 대단한지 모르고, 맡은 일이 빠지면 팀이 한 일인지 내가 한 일인지 모릅니다. 외울 것은 문장이 아니라 이 차례입니다.', '[2, 0, 1, 4, 3]', NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1821 AND order_index = 4);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1821, 5, '2분을 어디에 쓰나', '2분짜리 답을 녹음해 들어 보니 이렇게 나뉘었습니다.

```
회사와 서비스 소개   40초
시스템 구조 설명     45초
내가 한 일           20초
결과                 15초
```

무엇부터 고칠까요?', '면접관은 이 회사를 뽑는 것이 아닙니다. 네 줄 가운데 나를 알 수 있는 줄은 어느 것인가요?', NULL, NULL, '[]', 'choice', '["앞의 두 줄을 줄여 내가 한 일에 쓴다", "구조 설명을 늘려 어려운 일임을 알린다", "전체를 4분으로 늘려 모두 자세히 말한다", "결과를 빼고 물어볼 때만 말한다"]', 0, '배경은 이야기를 알아들을 만큼이면 됩니다. 두세 문장, 30초 안팎입니다. 나머지는 **내가 무엇을 보고 어떻게 정했는지**에 씁니다. 구조가 궁금하면 면접관이 묻습니다. 길게 늘리면 듣는 사람이 어디가 중요한지 놓칩니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1821 AND order_index = 5);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1821, 6, '우리가 했습니다', '지원자가 말합니다. "저희 팀은 배포를 자동화했습니다. 저희가 스크립트를 짜고 저희가 문서도 만들어서, 배포가 한 시간에서 10분으로 줄었습니다." 이 답에서 면접관이 알 수 **없는** 것은 무엇인가요?', '이 답을 같은 팀의 다른 사람이 그대로 말해도 어색하지 않습니다. 무엇이 빠졌다는 뜻일까요?', NULL, NULL, '[]', 'choice', '["팀이 바꾸기로 한 것이 무엇인지", "바꾸기 전과 뒤의 차이", "일이 끝까지 되었는지", "그 가운데 이 사람이 맡은 몫"]', 3, '팀의 일이라고 말하는 것은 정직하지만, 뽑히는 것은 팀이 아니라 나입니다. "팀이 배포를 자동화했고, **저는** 되돌리기 스크립트를 맡았습니다" 처럼 팀의 일과 내 몫을 나눠 말하세요. 반대로 팀의 일을 모두 내가 했다고 하면 다음 질문에서 금방 드러납니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1821 AND order_index = 6);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1821, 7, '빠진 조각 찾기', '어려운 문제를 푼 이야기입니다.

> 배치 작업이 새벽마다 멈췄습니다. 제가 당번이라 원인을 찾기로 했습니다. 로그를 시간대로 나눠 보니 백업과 겹치는 날에만 멈췄습니다. 그래서 두 작업의 시간을 떼어 놓고, 겹치면 알리는 경보를 만들었습니다.

무엇을 더하면 좋을까요?', '상황, 맡은 일, 한 행동은 모두 있습니다. 이야기를 듣고 나서 "그래서요?" 라는 말이 나오지 않나요?', NULL, NULL, '[]', 'choice', '["배치 작업이 쓰는 언어와 버전", "백업 도구를 고른 사람과 까닭", "그 뒤로 얼마나 멈췄는지", "당번을 정하는 팀의 규칙"]', 2, '행동까지 잘 말해 놓고 **결과를 빼먹는** 일이 가장 흔합니다. "그 뒤 석 달 동안 한 번도 멈추지 않았습니다" 한 문장이면 됩니다. 본인은 결과를 아니까 말한 줄 압니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1821 AND order_index = 7);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1821, 8, '숫자가 없을 때', '사내 문서를 정리한 이야기를 하려는데 얼마나 좋아졌는지 잰 적이 없습니다. 결과를 어떻게 말할까요?', '지어낸 숫자는 "그건 어떻게 재셨어요?" 한마디에 무너집니다. 재지 않았어도 눈으로 본 변화가 있지 않나요?', NULL, NULL, '[]', 'choice', '["검색 시간이 40% 줄었다고 어림해 말한다", "같은 질문이 그 뒤로 오지 않았다고 말한다", "잰 적이 없으니 결과는 말하지 않는다", "모두가 만족한 성공한 일이었다고 말한다"]', 1, '숫자가 있으면 좋지만 없으면 **눈으로 본 변화**를 말합니다. 매주 오던 질문이 끊긴 것, 새로 온 동료가 묻지 않고 해낸 것이 그렇습니다. "재 보지는 않았지만" 을 붙이면 더 믿음이 갑니다. "모두 만족했다" 는 무엇이 달라졌는지 알려 주지 않습니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1821 AND order_index = 8);
