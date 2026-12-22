-- 세트 1328. 여러 번 실행해도 안전하다 (NOT EXISTS 가드). 원본: scripts/content-gen 의 세트 정의(502~504 는 gen_pilot_sets.py, 그 밖은 new_sets/set1328.py). 새 설치는 02_content_snapshot.sql. docs/specs/spec_pilot_gap_sets.md
INSERT INTO quest_set (id, title, description, sandbox_type, category)
SELECT 1328, '트라이: 앞부분을 함께 쓰는 나무로 찾기와 자동 완성', '단어의 앞부분을 함께 쓰는 나무인 트라이를 익힙니다. 찾기 비용이 단어 수와 상관없는 이유, 단어 끝 표시, 노드에 개수를 적어 앞부분 세기, 해시·정렬과의 비교, 비트 트라이로 XOR 최댓값, 라우터의 최장 접두어 일치, 가지를 합친 압축 트라이를 퀴즈로 봅니다.', 'linux', '알고리즘'
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest_set WHERE id = 1328);
UPDATE quest_set SET display_order = 212, unit_id = (SELECT id FROM unit WHERE id = 212), icon = '🌿' WHERE id = 1328;
ALTER TABLE quest_set ADD COLUMN IF NOT EXISTS use_case VARCHAR(255) NULL;
UPDATE quest_set SET use_case = '자동 완성, 경로·도메인 규칙 찾기, 라우팅 표처럼 앞부분으로 찾는 기능을 데이터가 늘어도 느려지지 않게 만들 수 있어요.' WHERE id = 1328;

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1328, 1, '찾는 데 걸리는 시간', '명령어 100만 개를 트라이에 넣었습니다. 글자마다 한 칸씩 내려갑니다. 길이가 **8글자**인 명령어가 있는지 찾는 데 몇 걸음이 필요할까요?', '내려가는 걸음 수는 무엇으로 정해질까요?', NULL, NULL, '[]', 'choice', '["약 20걸음", "약 1000걸음", "최대 100만 걸음", "많아야 8걸음"]', 3, '글자 수만큼만 내려갑니다. 단어가 아무리 많아도 O(글자 수) 입니다. 정렬된 목록의 이진 탐색은 약 20번 비교하고, 비교마다 글자를 견줘야 합니다. 해시도 O(글자 수)지만 "이 앞부분으로 시작하는 단어" 는 답하지 못합니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1328 AND order_index = 1);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1328, 2, '단어 끝 표시가 없으면', '트라이에 `docker` 만 넣고 **단어 끝 표시를 하지 않았습니다**. `dock` 이 있는지 물으면 무슨 일이 생길까요?', 'd → o → c → k 는 모두 있는 길입니다.', NULL, NULL, '[]', 'choice', '["docker 를 물어도 없다고 답한다", "길이 끊겨 오류가 난다", "넣지 않은 dock 도 있다고 답한다", "dock 을 새 단어로 저장한다"]', 2, '길이 있다는 것은 **그 앞부분으로 시작하는 단어가 있다**는 뜻일 뿐입니다. 단어가 거기서 끝나는지 노드마다 표시해야 `dock` 과 `docker` 를 구별합니다. 표시 대신 그 단어의 횟수를 적으면 같은 단어를 여러 번 넣고 빼는 것도 됩니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1328 AND order_index = 2);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1328, 3, '앞부분으로 시작하는 단어 수', '"`kube` 로 시작하는 명령이 몇 개" 를 바로 답하려고, 단어를 넣을 때 지나는 노드마다 개수를 더합니다. 빈칸을 채우세요. 노드는 사전이고 개수는 `cnt` 열쇠에 둡니다.', '다음 글자의 노드가 없으면 만들고 그리로 내려갑니다. 그리고 그 노드를 지나간 단어가 하나 늘었습니다.', NULL, NULL, '[]', 'fill', '["ch", "+= 1", "word", "= 1", "-= 1"]', NULL, '물을 때는 `k-u-b-e` 네 걸음 내려가 `cnt` 를 읽으면 끝입니다. 아래쪽을 다 훑으며 세면 단어가 많을 때 느립니다. 이렇게 **넣을 때 길목마다 답을 적어 두는** 방법으로 개수 말고도 가장 많이 쓴 단어, 가장 짧은 단어 등을 미리 적어 자동 완성을 바로 답합니다. 단어를 뺄 때는 같은 길을 내려가며 1씩 뺍니다. (글자 열쇠는 한 글자라 `cnt` 와 겹치지 않습니다.)', '[0, 1]', 'node = root
for ch in word:
    node = node.setdefault({0}, {''cnt'': 0})
    node[''cnt''] {1}', NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1328 AND order_index = 3);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1328, 4, '트라이의 약점', '트라이를 쓸 때 가장 조심해야 할 점은 무엇인가요?', '노드 하나에 글자 하나입니다. 단어 100만 개, 평균 10글자이고 겹치는 앞부분이 적다면 노드가 몇 개일까요?', NULL, NULL, '[]', 'choice', '["노드가 많아 메모리를 많이 쓴다", "긴 단어를 넣으면 나무가 기울어 다시 균형을 잡아야 한다", "단어가 많아지면 찾기가 점점 느려진다", "넣은 순서에 따라 답이 달라진다"]', 0, '노드가 1000만 개 가까이 될 수 있고, 파이썬 사전으로 만들면 노드마다 수백 바이트라 몇 GB 가 됩니다. 자식이 하나뿐인 노드들을 한 칸으로 합치는 **압축 트라이**(기수 트리)로 줄이거나, 단어를 정렬해 이진 탐색으로 앞부분 구간을 찾는 방법을 씁니다. 나무의 모양은 넣는 순서와 상관이 없습니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1328 AND order_index = 4);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1328, 5, '정렬로도 될까', '바뀌지 않는 단어 목록에서 "이 앞부분으로 시작하는 단어 수" 만 물을 때, 트라이 없이 할 수 있는 좋은 방법은 무엇인가요?', '사전순으로 정렬하면 같은 앞부분으로 시작하는 단어들이 어디에 있을까요?', NULL, NULL, '[]', 'choice', '["단어마다 해시를 구해 앞부분 해시와 비교한다", "단어 길이별로 나눠 가장 긴 묶음만 훑는다", "앞 글자로 묶은 뒤 그 묶음을 처음부터 끝까지 센다", "정렬한 뒤 앞부분 구간의 양 끝을 이진 탐색한다"]', 3, '정렬하면 같은 앞부분끼리 붙어 있어, 시작과 끝 자리의 차이가 개수입니다. 질문마다 O(글자 수 × log n) 이고 메모리도 적습니다. 단어가 계속 **추가·삭제**되거나 글자를 하나씩 입력할 때마다 이어서 좁혀야 하면 트라이가 낫습니다. 단어의 해시는 앞부분의 해시와 관계가 없어 쓸 수 없습니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1328 AND order_index = 5);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1328, 6, '비트 트라이로 XOR 최댓값', '수들을 **높은 비트부터** 한 칸씩 내려가는 트라이에 넣었습니다. 주어진 x 와 XOR 한 값이 가장 큰 수를 찾으려면 칸마다 어떻게 내려가야 할까요?', 'XOR 에서 1 이 되려면 두 비트가 어때야 할까요? 높은 자리의 1 하나는 아래 자리를 모두 합친 것보다 큽니다.', NULL, NULL, '[]', 'choice', '["x 의 비트와 같은 쪽이 있으면 그리로", "단어가 더 많이 있는 쪽으로", "x 의 비트와 반대쪽이 있으면 그리로", "늘 1 이 있는 쪽으로"]', 2, '반대 비트로 가면 그 자리의 XOR 이 1 이 됩니다. 높은 자리의 1 이 아래 모든 자리보다 크니 탐욕으로 골라도 됩니다. 반대쪽이 없으면 같은 쪽으로 갈 수밖에 없습니다. 32비트면 32걸음에 끝나, 수가 100만 개여도 모두 비교할 필요가 없습니다. 같은 쪽으로 가면 XOR 이 가장 **작은** 수를 찾습니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1328 AND order_index = 6);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1328, 7, '라우터의 최장 접두어 일치', '라우팅 표에 `10.0.0.0/8`, `10.1.0.0/16`, `10.1.2.0/24` 가 있습니다. 주소의 비트를 따라 트라이를 내려가며 `10.1.9.9` 가 갈 곳을 정합니다. 언제의 규칙을 써야 할까요?', '10.1.9.9 는 앞 두 규칙에 맞고 세 번째에는 맞지 않습니다. 더 자세한 규칙이 이깁니다.', NULL, NULL, '[]', 'choice', '["처음으로 만난 규칙", "내려가다 마지막으로 만난 규칙", "표에 가장 먼저 적힌 규칙", "더 내려갈 곳이 없을 때 그 자리의 규칙"]', 1, '/8 을 지나고 /16 을 지난 뒤 길이 끊기므로 마지막으로 만난 `10.1.0.0/16` 을 씁니다. 내려가며 규칙을 만날 때마다 **기억해 두었다가** 끊기면 그것을 답합니다. 끊긴 자리에는 규칙이 없을 수 있습니다. 리눅스 커널의 라우팅 표가 압축 트라이(LC-trie)로 이렇게 찾습니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1328 AND order_index = 7);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1328, 8, '자동 완성을 답하는 과정', '노드마다 "이 아래에서 가장 많이 쓴 단어" 를 적어 둔 트라이로, 사용자가 `kub` 를 입력했을 때 추천 단어를 보여 줍니다. 준비부터 순서대로 놓으세요.', '답을 미리 적어 두어야 물을 때 아래를 훑지 않습니다.', NULL, NULL, '[]', 'order', '["길이 있으면 그 노드에 적힌 단어를, 끊겼으면 추천 없음을 보여 준다", "모든 단어를 넣을 때까지 되풀이해 준비를 끝낸다", "지나는 노드마다 적힌 단어보다 지금 단어가 더 많이 쓰였으면 바꿔 적는다", "단어를 하나 꺼내 첫 글자부터 노드를 따라 내려가며 없는 노드는 만든다", "입력 k, u, b 를 따라 세 칸 내려간다"]', NULL, '준비는 모든 단어의 글자 수 합만큼, 물을 때는 입력 글자 수만큼입니다. 추천을 세 개 보여 주려면 노드마다 상위 셋을 적습니다. 단어의 횟수가 줄어들 수 있으면 적어 둔 답을 고치기 어려워, 주기적으로 다시 만들거나 아래에서 위로 다시 계산합니다.', '[3, 2, 1, 4, 0]', NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1328 AND order_index = 8);
