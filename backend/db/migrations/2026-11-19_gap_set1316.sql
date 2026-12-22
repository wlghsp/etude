-- 세트 1316. 여러 번 실행해도 안전하다 (NOT EXISTS 가드). 원본: scripts/content-gen 의 세트 정의(502~504 는 gen_pilot_sets.py, 그 밖은 new_sets/set1316.py). 새 설치는 02_content_snapshot.sql. docs/specs/spec_pilot_gap_sets.md
INSERT INTO quest_set (id, title, description, sandbox_type, category)
SELECT 1316, '배열·연결 리스트·해시 테이블의 속: 왜 어떤 일은 빠르고 어떤 일은 느린가', '늘 쓰는 자료구조가 메모리에서 어떻게 생겼는지 봅니다. 동적 배열이 자리를 늘리는 방식, 연결 리스트의 끼워 넣기와 찾기, 원형 버퍼, 해시 충돌을 푸는 두 방식(체이닝·개방 주소법)과 재해시, 토끼와 거북이로 순환 찾기를 퀴즈로 익힙니다.', 'linux', '알고리즘'
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest_set WHERE id = 1316);
UPDATE quest_set SET display_order = 200, unit_id = (SELECT id FROM unit WHERE id = 200), icon = '🧱' WHERE id = 1316;
ALTER TABLE quest_set ADD COLUMN IF NOT EXISTS use_case VARCHAR(255) NULL;
UPDATE quest_set SET use_case = '목록이 커졌을 때 느려지는 연산을 미리 알아보고, 배열·연결 리스트·해시 중 무엇을 쓸지 이유를 들어 고를 수 있어요.' WHERE id = 1316;

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1316, 1, '양쪽 끝이 모두 빠른 까닭', '원형 버퍼는 칸 8개짜리 배열과 "맨 앞 자리" `head`, "개수" `size` 로 큐를 만듭니다. 끝에 다다르면 0번 칸으로 돌아옵니다. `head = 6`, `size = 4` 일 때 새 값은 **몇 번 칸**에 들어가나요?', '지금 값들은 6번 칸부터 차례로 놓여 있고, 7번 다음은 0번입니다.', NULL, NULL, '[]', 'choice', '["4번", "10번", "6번", "2번"]', 3, '`(head + size) % 8 = 10 % 8 = 2` 입니다. 값은 6, 7, 0, 1번 칸에 있습니다. 맨 앞을 뺄 때도 `head` 만 한 칸 옮기면 되어 아무것도 밀지 않습니다. 배열의 맨 앞에서 빼는 `list.pop(0)` 이 O(n) 인 것과 다릅니다. 소켓 버퍼와 최근 로그 N 줄 보관이 이 모양이고, 파이썬에서는 `collections.deque` 를 쓰면 됩니다(안은 작은 배열들을 이은 리스트입니다).', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1316 AND order_index = 1);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1316, 2, '꽉 찬 배열을 얼마나 늘릴까', '동적 배열은 자리가 차면 더 큰 새 자리를 잡고 값을 **모두 복사**합니다. 값을 n 개 차례로 붙일 때, 늘리는 방법에 따른 총 복사량을 바르게 말한 것은 무엇인가요?', '두 배씩이면 복사량이 1 + 2 + 4 + … 입니다. 100칸씩이면 100 + 200 + 300 + … 입니다.', NULL, NULL, '[]', 'choice', '["두 배씩은 O(n log n), 100칸씩은 O(n)", "두 방법 모두 O(n) 으로 차이가 없다", "두 배씩은 O(n), 100칸씩은 O(n²)", "두 방법 모두 O(n²) 이지만 두 배가 조금 낫다"]', 2, '두 배씩이면 1 + 2 + 4 + … + n < 2n 이라 하나 붙이는 데 평균 O(1) 입니다(상각). 100칸씩이면 100 + 200 + … + n ≈ n²/200 이라 n 이 커지면 제곱으로 늘어납니다. 꼭 두 배가 아니어도 **일정한 비율**로 늘리면 O(n) 입니다(파이썬 list 는 약 1.125배).', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1316 AND order_index = 2);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1316, 3, '연결 리스트가 이기는 때', '연결 리스트는 값마다 **다음 값의 위치**를 함께 적어 둡니다. 다음 중 배열보다 연결 리스트가 빠른 일은 무엇인가요?', '연결 리스트에서 k 번째로 가려면 처음부터 k 번 따라가야 합니다.', NULL, NULL, '[]', 'choice', '["앞에서 50만 번째 값을 바로 읽기", "위치를 이미 아는 값 바로 뒤에 끼우기", "정렬된 값에서 이진 탐색하기", "처음부터 끝까지 차례로 더하기"]', 1, '끼울 자리의 노드를 이미 쥐고 있으면 앞뒤 연결 두세 개만 고치면 되어 O(1) 입니다. k 번째 읽기는 O(k) 이고, 가운데로 바로 갈 수 없으니 이진 탐색도 이득이 없습니다. 차례로 읽기는 둘 다 O(n) 이지만 붙어 있는 배열이 CPU 캐시 덕에 더 빠릅니다. "자리 찾기" 까지 빨라야 하면 이름 → 노드 사전을 함께 둡니다. LRU 캐시가 그 조합입니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1316 AND order_index = 3);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1316, 4, '토끼와 거북이', '연결을 따라가다 **제자리를 도는지**(순환) 메모리를 더 쓰지 않고 알아내는 방법입니다. 거북이는 한 칸씩, 토끼는 두 칸씩 갑니다. 순환이 있으면 둘은 언젠가 만납니다. 빈칸을 채우세요.', '토끼는 거북이보다 한 번에 한 칸 더 갑니다.', NULL, NULL, '[]', 'fill', '["fast.next.next", "fast.next", "slow.next.next", "head.next"]', NULL, '토끼가 순환 안에 들어오면 거북이와의 거리가 매번 1 씩 줄어 반드시 만납니다. 만난 뒤 하나를 처음으로 돌려 둘 다 한 칸씩 가면 **순환이 시작되는 곳**에서 다시 만납니다(플로이드 방법). `fast.next` 면 둘이 같은 속도라 첫걸음부터 늘 같은 자리여서 순환이 없어도 있다고 합니다. 지나온 곳을 집합에 적는 방법도 되지만 메모리가 O(n) 듭니다.', '[0]', 'slow = fast = head
while fast and fast.next:
    slow = slow.next
    fast = {0}
    if slow is fast:
        print("순환 있음"); break', NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1316 AND order_index = 4);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1316, 5, '같은 칸에 두 열쇠가 오면', '해시 테이블은 `hash(열쇠) % 칸수` 번째 칸에 값을 둡니다. 서로 다른 열쇠가 같은 칸에 오는 **충돌**을 푸는 방법 가운데, 칸마다 작은 목록을 달아 거기에 이어 두는 방식의 이름은 무엇인가요?', '칸에서 값들이 사슬처럼 이어집니다.', NULL, NULL, '[]', 'choice', '["선형 탐사(linear probing)", "재해시(rehashing)", "이중 해싱(double hashing)", "체이닝(chaining)"]', 3, '칸마다 목록을 달면 체이닝입니다. 선형 탐사와 이중 해싱은 표 안의 **다른 빈칸**을 찾아가는 개방 주소법입니다(선형 탐사는 바로 다음 칸, 이중 해싱은 두 번째 해시만큼 건너뜀). 재해시는 칸 수를 늘려 모두 다시 놓는 일입니다. 자바 HashMap 은 체이닝, 파이썬 dict 는 개방 주소법을 씁니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1316 AND order_index = 5);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1316, 6, '지운 칸을 그냥 비우면', '선형 탐사 해시 테이블에서 A, B, C 가 모두 3번 칸에 와서 3, 4, 5번 칸에 차례로 놓였습니다. 찾을 때는 3번부터 보다가 **빈칸을 만나면 없다고** 답합니다. 이때 B 를 지우며 4번 칸을 그냥 비우면 어떻게 될까요?', 'C 를 찾을 때 어느 칸들을 거치는지 따라가 보세요.', NULL, NULL, '[]', 'choice', '["A 를 찾을 때 5번 칸까지 보게 된다", "다음에 넣는 값이 3번 칸의 A 를 덮어쓴다", "C 가 있는데도 없다고 답한다", "C 가 저절로 4번 칸으로 당겨진다"]', 2, 'C 를 찾으면 3번(A) 다음 4번이 비어 있어 거기서 멈추고 "없음" 이라고 답합니다. 그래서 지운 칸에는 **지워졌다는 표시**(tombstone)를 남겨 탐사가 계속 지나가게 합니다. 표시가 많이 쌓이면 찾기가 느려져 표를 새로 만들어 정리합니다. 체이닝에는 이 문제가 없습니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1316 AND order_index = 6);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1316, 7, '해시가 느려지는 때', '해시 테이블의 찾기는 평균 O(1) 입니다. 그런데 모든 열쇠가 **한 칸으로 몰리면** 어떻게 될까요?', '한 칸에 달린 목록에서 찾는 것과 같습니다.', NULL, NULL, '[]', 'choice', '["찾기 한 번이 O(log n) 이 된다", "찾기 한 번이 O(n) 이 된다", "칸 수를 두 배로 늘리면 늘 해결된다", "넣기만 느려지고 찾기는 그대로다"]', 1, '모두 한 칸이면 목록 하나를 끝까지 훑는 셈이라 O(n) 입니다. 해시 값 자체가 같으면 칸을 늘려도 여전히 한 칸입니다. 공격자가 일부러 같은 해시가 나는 요청을 보내 서버를 느리게 만든 사례(HashDoS)가 있어, 파이썬은 실행할 때마다 문자열 해시에 임의의 값을 섞습니다. 자바 HashMap 은 한 칸이 길어지면 트리로 바꿔 O(log n) 으로 막습니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1316 AND order_index = 7);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1316, 8, '재해시 하는 순서', '체이닝 해시 테이블에 값을 **넣은 뒤** 적재율(값 수 ÷ 칸 수)이 0.75 를 넘으면 칸을 두 배로 늘립니다. 넣기 한 번에서 일어나는 일을 순서대로 놓으세요.', '칸 번호는 칸 수에 따라 달라집니다. 옛 표를 버리는 것은 다 옮긴 다음입니다.', NULL, NULL, '[]', 'order', '["다 옮긴 뒤 옛 표를 버리고 새 표를 쓴다", "넘었으면 칸이 두 배인 빈 표를 새로 만든다", "옛 표의 값마다 새 칸 수로 나머지를 다시 구해 옮긴다", "방금 넣은 값까지 센 적재율이 0.75 를 넘었는지 본다", "열쇠의 해시를 지금 칸 수로 나눈 나머지로 칸을 정해 값을 넣는다"]', NULL, '칸 번호가 `hash % 칸수` 이므로 칸 수가 바뀌면 값마다 자리를 다시 구해야 합니다. 그래서 재해시 한 번은 O(n) 이지만, 두 배씩 늘리면 드물게 일어나 넣기 한 번의 평균은 O(1) 입니다. 값이 아주 많은 서비스에서는 이 순간의 멈춤을 줄이려고 조금씩 나눠 옮기기도 합니다(Redis 의 점진적 재해시).', '[4, 3, 1, 2, 0]', NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1316 AND order_index = 8);
