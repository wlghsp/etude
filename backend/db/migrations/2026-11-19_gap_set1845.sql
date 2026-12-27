-- 세트 1845. 여러 번 실행해도 안전하다 (NOT EXISTS 가드). 원본: scripts/content-gen 의 세트 정의(502~504 는 gen_pilot_sets.py, 그 밖은 new_sets/set1845.py). 새 설치는 02_content_snapshot.sql. docs/specs/spec_pilot_gap_sets.md
INSERT INTO quest_set (id, title, description, sandbox_type, category)
SELECT 1845, '모의 뒤 돌아보기: 틀린 까닭 가르기, 돌아갈 단원, 준비가 되었는지', '모의 인터뷰를 보고 풀이만 읽고 넘어가면 같은 곳에서 또 막힙니다. 왜 막혔는지 가르고, 다음에 무엇을 연습할지 정하는 법입니다.', 'quiz', '코딩 인터뷰'
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest_set WHERE id = 1845);
UPDATE quest_set SET display_order = 1053, unit_id = (SELECT id FROM unit WHERE id = 229), icon = '🪞' WHERE id = 1845;
ALTER TABLE quest_set ADD COLUMN IF NOT EXISTS use_case VARCHAR(255) NULL;
UPDATE quest_set SET use_case = '문제를 많이 푸는 대신 막힌 까닭에 맞는 연습을 골라, 같은 시간으로 더 빨리 나아질 수 있어요.' WHERE id = 1845;

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1845, 1, '무엇이 모자랐나', '모의 인터뷰 한 문제를 이렇게 마쳤습니다.

```
 3분  조건을 되묻고 예시를 만들었다
 5분  방법과 비용을 말했다. 풀이와 같은 방법이었다
38분  번호가 하나씩 밀려 세 번 고쳤다. 시간이 끝났다
```

다음 한 주에 가장 도움이 될 연습은 무엇인가요?', '방법은 5분 만에 맞게 나왔습니다. 33분은 어디에 쓰였나요?', NULL, NULL, '[]', 'choice', '["아는 방법을 짧게 쓰고 손으로 따라가 본다", "문제만 보고 방법 고르는 연습을 하루에 스무 개씩 한다", "더 어려운 모의 인터뷰로 바로 넘어가 익숙해진다", "쓰기 전에 되물을 것을 지금보다 두 배로 늘린다"]', 0, '막힌 곳은 방법이 아니라 **옮겨 쓰기**였습니다. 이진 탐색, 너비 우선 탐색처럼 아는 것을 열 줄 안팎으로 쓰고, 돌리기 전에 작은 입력으로 따라가는 연습이 맞습니다. 방법 고르기는 이미 잘합니다. 모의 뒤에는 이렇게 **몇 분에 무엇을 했는지**부터 적어 보세요.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1845 AND order_index = 1);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1845, 2, '막힌 곳마다 다른 연습', '막힌 까닭이 다르면 할 일도 다릅니다. 짝을 맞추세요.', '모르는 것과, 알지만 느린 것과, 잘못 들은 것은 서로 다른 문제입니다.', NULL, NULL, '[]', 'fill', '["같은 문제를 며칠 뒤 시간을 줄여 다시 푼다", "그 방법의 첫 실습으로 돌아간다", "풀이 코드를 통째로 외운다", "예시의 답을 먼저 말해 확인받는 버릇을 들인다", "새로운 언어로 바꿔 준비한다"]', NULL, '모르는 방법을 만났을 때 비슷한 어려운 문제를 더 푸는 것은 돌아가는 길입니다. 가장 쉬운 것 두세 개로 **모양을 익힌 뒤** 돌아오세요. 외운 풀이는 조건이 하나 바뀌면 쓸 수 없습니다.', '[1, 3, 0]', '풀이를 보니 처음 보는 방법이었다 → {0}
문제를 다르게 알아듣고 풀었다 → {1}
다 맞게 갔는데 10분이 모자랐다 → {2}', NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1845 AND order_index = 2);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1845, 3, '어느 단원으로 돌아갈까', '모의에서 막힌 문제입니다. `알고리즘` 분야의 **어느 단원**으로 돌아가면 좋을까요?', '답이 무엇인지보다 무엇을 되풀이하는지 보세요. 하나씩 놓아 보기, 되는지 보며 좁히기, 미리 더해 두기 가운데 어느 것인가요?', NULL, NULL, '[]', 'fill', '["누적 합·차분 배열·스위프 라인", "스택과 큐", "완전 탐색과 백트래킹", "문자열 검색", "이진 탐색"]', NULL, '**모두 구하기**는 하나씩 놓아 보고 안 되면 되돌립니다. **가장 무거운 것을 가볍게**는 무게의 한도를 하나 정해 되는지 보고 절반씩 좁힙니다. **같은 표에 여러 번 묻기**는 앞에서부터의 합을 미리 적어 둡니다. 다른 말들도 돌아갈 곳이 있습니다. 본 적 있나, 몇 번 나왔나는 **해시와 집합**. 가장 짧은 걸음은 **그래프**, 값이 다른 길은 **최단 경로**. 넓힐수록 값이 커지기만 하는 가장 긴 구간은 **투 포인터와 윈도우**. 나보다 큰 것이 처음 나오는 곳은 **스택과 큐**. 모두 몇 가지인지 수만 세면 **동적 계획법 기초**. 위아래로 이어진 것은 **트리와 이진 탐색 트리**. 화살표로 이어진 줄은 **배열·연결 리스트·해시 테이블의 속** 입니다.', '[2, 4, 0]', '서로 싫어하는 사람을 피해 앉히는 자리표를 모두 구하기 → {0}
짐을 차례대로 다섯 묶음으로 나눠, 가장 무거운 묶음을 되도록 가볍게 하기 → {1}
"4월부터 6월까지 손님은 모두 몇 명" 을 10만 번 답하기 → {2}', NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1845 AND order_index = 3);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1845, 4, '풀이를 읽고 나서', '못 푼 문제의 풀이를 읽었습니다. 한 줄씩 따라가니 모두 이해됩니다. 이제 이 문제를 풀 수 있는지 **알아보는** 가장 좋은 방법은 무엇인가요?', '노래를 들으면 아는 노래인데, 혼자 부르려면 가사가 안 나온 적이 있지 않나요?', NULL, NULL, '[]', 'choice', '["풀이를 한 번 더 천천히 읽어 막히는 줄이 없는지 본다", "이틀쯤 뒤 빈 화면에서 풀이 없이 처음부터 써 본다", "풀이를 보면서 그대로 따라 쳐 보고 통과하는지 본다", "같은 방법을 쓰는 풀이를 여러 개 찾아 견줘 본다"]', 1, '읽어서 아는 것과 **꺼내 쓰는 것**은 다릅니다. 읽을 때 술술 넘어가면 할 수 있다고 착각하기 쉽습니다. 바로 다시 쓰면 방금 본 기억으로 써지니 하루 이틀 두었다가 해 보세요. 막힌 줄이 곧 아직 모르는 곳입니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1845 AND order_index = 4);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1845, 5, '두 주가 남았다', '모의 스무 문제를 풀고 방법별로 적어 보니 이렇습니다. 면접까지 두 주 남았습니다. 어디에 시간을 가장 많이 쓸까요?

```
방법             나온 수   푼 수   못 푼 까닭
해시와 집합          8        8     -
너비 우선 탐색       6        2     방문 표시와 거리 셈에서 틀림
구간 정렬            4        3     시간이 조금 모자람
세그먼트 트리        1        0     처음 봄
최대 유량            1        0     처음 봄
```', '잃은 문제의 수와, 두 주 안에 되찾을 수 있는지를 함께 보세요.', NULL, NULL, '[]', 'choice', '["너비 우선 탐색", "세그먼트 트리와 최대 유량", "해시와 집합", "구간 정렬"]', 0, '너비 우선 탐색은 **자주 나오고, 많이 잃었고, 까닭도 압니다.** 네 문제를 되찾을 수 있습니다. 처음 보는 두 가지가 더 불안하지만 드물게 나오고 배우는 데 오래 걸립니다. 잘하는 것을 되풀이하면 마음은 편해도 점수는 그대로입니다. 약한 것 전부가 아니라 **되찾을 것이 많은 약한 것**부터입니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1845 AND order_index = 5);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1845, 6, '준비가 되었다는 신호', '네 사람이 "이제 준비된 것 같아요" 라고 합니다. 누구의 까닭이 가장 믿을 만한가요?', '면접에서는 어떤 문제를 만나나요? 그 상황과 가장 닮은 것을 잰 사람을 찾으세요.', NULL, NULL, '[]', 'choice', '["\\"지금까지 푼 문제가 300개를 넘었습니다.\\"", "\\"유명한 문제 100개의 풀이를 모두 설명할 수 있습니다.\\"", "\\"이미 푼 문제는 다시 풀어도 10분이 안 걸립니다.\\"", "\\"처음 보는 문제 열에 일곱을 시간 안에 풀었습니다.\\""]', 3, '면접에서 만나는 것은 **처음 보는 문제**이고 시계가 있습니다. 그 상황에서 잰 값이 가장 믿을 만합니다. 푼 수나 외운 풀이는 노력의 크기이지 결과가 아닙니다. 일곱이라는 숫자에 매일 필요는 없습니다. 풀지 못한 셋에서도 느린 답과 비용을 말했다면 더 좋습니다. 이 분야의 모의 문제도 **처음 풀 때 한 번**만 그렇게 잴 수 있으니 아껴서 쓰세요.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1845 AND order_index = 6);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1845, 7, '면접 전날 밤', '내일 오전이 면접입니다. 오늘 저녁 두 시간을 어떻게 쓸까요?', '오늘 밤에 새로 배운 것을 내일 아침에 쓸 수 있을까요? 내일 아침에 생기면 곤란한 일은 무엇인가요?', NULL, NULL, '[]', 'choice', '["아직 못 본 어려운 방법을 하나라도 더 익혀 둔다", "시간을 재고 가장 어려운 모의를 이어서 두 번 본다", "전에 푼 문제 하나를 풀고 화면 공유와 접속을 확인한다", "자주 나오는 문제의 풀이를 있는 대로 훑어 읽는다"]', 2, '하룻밤에 느는 것은 적고, 못 푼 문제는 **자신감**을 가져갑니다. 풀 줄 아는 문제 하나로 손을 풀고, 마이크와 화면 공유, 쓸 편집기를 확인하고, 이야기 세 개를 소리 내어 한 번 말하면 충분합니다. 접속이 안 돼서 5분을 날리는 일은 미리 막을 수 있습니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1845 AND order_index = 7);
