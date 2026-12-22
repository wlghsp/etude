-- 세트 1331. 여러 번 실행해도 안전하다 (NOT EXISTS 가드). 원본: scripts/content-gen 의 세트 정의(502~504 는 gen_pilot_sets.py, 그 밖은 new_sets/set1331.py). 새 설치는 02_content_snapshot.sql. docs/specs/spec_pilot_gap_sets.md
INSERT INTO quest_set (id, title, description, sandbox_type, category)
SELECT 1331, '세그먼트 트리: 구간을 반씩 나눠 담고 바꾸면서 묻기', '배열을 반씩 나눈 구간마다 답을 하나씩 적어 두는 세그먼트 트리를 익힙니다. 펜윅 트리로 안 되는 최솟값·최댓값, 질문이 마디 몇 개로 나뉘는지, 구간 전체를 고치는 느린 갱신, 마디에 무엇을 담을지, 좌표가 아주 클 때를 퀴즈로 봅니다.', 'linux', '알고리즘'
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest_set WHERE id = 1331);
UPDATE quest_set SET display_order = 215, unit_id = (SELECT id FROM unit WHERE id = 215), icon = '🌳' WHERE id = 1331;
ALTER TABLE quest_set ADD COLUMN IF NOT EXISTS use_case VARCHAR(255) NULL;
UPDATE quest_set SET use_case = '값이 계속 바뀌는 지표에서 구간 최댓값, 최솟값, 남은 자리 같은 질문을 데이터가 많아도 바로 답할 수 있어요.' WHERE id = 1331;

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1331, 1, '펜윅 트리로 부족한 때', '서버 10만 대의 응답 시간이 계속 바뀝니다. 다음 중 펜윅 트리로는 곧바로 안 되고 **세그먼트 트리**가 알맞은 질문은 무엇인가요?', '펜윅 트리의 구간 답은 "r 까지 − l 앞까지" 로 만듭니다. 뺄셈으로 되돌릴 수 없는 것은 무엇일까요?', NULL, NULL, '[]', 'choice', '["l~r번의 합", "l~r번에서 1초를 넘는 서버의 수", "l~r번의 최댓값", "1~r번의 합을 r+1 로 나눈 값"]', 2, '앞부분의 최댓값 두 개를 안다고 가운데 구간의 최댓값이 나오지는 않습니다. 합과 개수는 뺄 수 있어 펜윅 트리로 충분합니다. 세그먼트 트리는 구간을 **겹치지 않는 조각으로 나눠 합치기만** 하므로 뺄 수 없는 연산도 됩니다. 대신 코드가 길고 메모리를 2~4배 씁니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1331 AND order_index = 1);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1331, 2, '질문은 마디 몇 개로 나뉠까', '배열 8칸(0~7번)의 세그먼트 트리입니다. 뿌리는 0~7, 자식은 0~3 과 4~7, 그 아래는 두 칸씩, 맨 아래는 한 칸씩입니다. 1~6번 구간을 **가장 적은 마디**로 정확히 덮으면 몇 개인가요?', '통째로 들어가는 가장 큰 마디부터 고르세요. 2~3 은 한 마디입니다.', NULL, NULL, '[]', 'choice', '["2개", "4개", "3개", "6개"]', 1, '[1], [2~3], [4~5], [6] 의 네 개입니다. 층마다 왼쪽 끝과 오른쪽 끝에서 하나씩만 고르게 되므로 어떤 구간이든 많아야 약 2 log₂ n 개입니다. 그래서 n 이 100만이어도 40개 안팎만 보면 됩니다. [1~2] 나 [3~4] 같은 마디는 이 트리에 없습니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1331 AND order_index = 2);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1331, 3, '반복문으로 구간 최댓값', '잎을 `size`번부터 놓은 배열 트리에서 l 이상 **r 미만** 구간의 최댓값을 구합니다. 빈칸을 채우세요.', '왼쪽 끝이 오른쪽 자식(홀수)이면 부모가 구간 밖까지 덮으므로 자신을 쓰고 한 칸 옮깁니다. 시작값은 max 에 아무 영향이 없는 값이어야 합니다.', NULL, NULL, '[]', 'fill', '["float(''-inf'')", "l & 1", "float(''inf'')", "l % 2 == 0", "0"]', NULL, '연산에 영향을 주지 않는 값을 **항등원**이라고 합니다. 합은 0, 최댓값은 −∞, 최솟값은 +∞, 최대공약수는 0 입니다. 최댓값의 시작을 0 으로 두면 값이 모두 음수일 때 틀립니다. 값 하나를 바꿀 때는 잎을 고치고 `i //= 2` 로 올라가며 두 자식을 다시 합칩니다.', '[0, 1]', 'best = {0}
l += size; r += size
while l < r:
    if {1}:
        best = max(best, tree[l]); l += 1
    if r & 1:
        r -= 1; best = max(best, tree[r])
    l //= 2; r //= 2', NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1331 AND order_index = 3);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1331, 4, '구간 전체에 더하기', '구간의 모든 칸에 v 를 더하는 일이 잦습니다. 잎까지 내려가 하나씩 고치면 O(n) 입니다. **느린 갱신**(lazy propagation)은 이 일을 어떻게 줄이나요?', '통째로 덮인 마디의 아래쪽은 누가 물어보기 전까지는 정확하지 않아도 됩니다.', NULL, NULL, '[]', 'choice', '["하루에 한 번 몰아서 모든 잎을 고친다", "고친 칸이 절반을 넘으면 트리를 새로 만든다", "잎은 두고 뿌리의 값만 고친다", "덮인 마디에 표시만 하고 필요할 때 내린다"]', 3, '구간을 덮는 마디 O(log n)개에 "아래 전체에 +v" 라는 표시를 남깁니다. 나중에 그 아래로 내려갈 일이 생기면 그때 두 자식에게 표시를 넘깁니다. 고치기와 묻기가 모두 O(log n) 입니다. 뿌리만 고치면 일부 구간을 물었을 때 틀립니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1331 AND order_index = 4);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1331, 5, '합 트리에 표시를 남기면', '마디마다 **합**을 담은 트리에서, 칸 8개를 덮는 마디에 "전체에 +5" 표시를 남깁니다. 이 마디의 합은 어떻게 고쳐야 하나요?', '8칸이 저마다 5 씩 늘어납니다.', NULL, NULL, '[]', 'choice', '["5 를 더한다", "그대로 둔다", "40 을 더한다", "5 를 곱한다"]', 2, '합은 `칸 수 × v` 만큼, 최댓값은 칸 수와 상관없이 `v` 만큼 바뀝니다. 연산마다 표시가 마디 값에 주는 영향이 달라서, 느린 갱신을 짤 때는 **표시를 마디에 적용하는 법**과 **표시 둘을 겹치는 법**을 먼저 정해야 합니다. "+v" 끼리는 더하면 되지만 "모두 v 로 바꾸기" 는 나중 것이 앞의 것을 지웁니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1331 AND order_index = 5);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1331, 6, '마디에 무엇을 담을까', '값이 바뀌는 배열에서 **이어진 구간의 최대 합**을 물으려 합니다. 두 자식의 답을 합쳐 부모의 답을 만들려면, 마디마다 구간 합과 "안에서 가장 큰 이어진 합" 말고 무엇이 더 있어야 하나요?', '가장 좋은 구간이 두 자식의 경계에 걸쳐 있을 때를 생각해 보세요.', NULL, NULL, '[]', 'choice', '["왼쪽 자식의 최댓값과 오른쪽 자식의 최솟값, 그리고 두 자식의 칸 수", "왼쪽 끝에서 시작하는 최대 합과 오른쪽 끝에서 끝나는 최대 합", "구간을 정렬한 결과", "가장 큰 값의 위치"]', 1, '경계에 걸친 구간은 `왼쪽 자식의 "오른쪽 끝에서 끝나는 최대 합" + 오른쪽 자식의 "왼쪽 끝에서 시작하는 최대 합"` 입니다. 그래서 네 가지를 담으면 부모의 네 가지도 만들 수 있습니다. 세그먼트 트리 문제의 핵심은 **두 조각을 합치면 답이 되는 정보**를 찾는 것입니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1331 AND order_index = 6);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1331, 7, '좌표가 10억까지라면', '시각이 0~10억인데 실제로 쓰는 시각은 10만 개뿐이고, 명령을 모두 미리 받아 두었습니다. 세그먼트 트리를 어떻게 만들까요?', '값의 크기는 중요하지 않고 서로의 앞뒤만 중요할 때가 많습니다.', NULL, NULL, '[]', 'choice', '["나온 시각만 정렬해 순번으로 바꾼다", "10억 칸짜리 배열을 그대로 만든다", "시각을 10만으로 나눈 나머지를 쓴다", "시각을 문자열로 바꿔 사전에 넣는다"]', 0, '이것이 **좌표 압축**입니다. 칸이 10만 개로 줄어듭니다. 명령을 미리 알 수 없다면 필요한 마디만 그때 만드는 **동적 세그먼트 트리**를 씁니다. 나머지를 쓰면 다른 시각이 한 칸에 섞이고 순서도 사라집니다. 고칠 때마다 바뀐 마디만 새로 만들어 옛 모습을 남기면 과거 시점도 물을 수 있는 **지속(persistent)** 트리가 됩니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1331 AND order_index = 7);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1331, 8, '느린 갱신으로 구간에 더하기', '마디 하나에서 "l~r 에 v 더하기" 를 처리하는 재귀 함수입니다. 구간과 **일부만** 겹치는 마디가 하는 일을 순서대로 놓으세요.', '자식에게 새 일을 시키기 전에 밀린 일을 먼저 넘겨야 하고, 자기 값은 자식이 끝나야 고칠 수 있습니다.', NULL, NULL, '[]', 'order', '["남아 있던 표시를 두 자식에게 내려보낸다", "구간에 통째로 덮이는지 보고, 아니라서 내려가기로 한다", "두 자식의 값을 합쳐 자기 값을 고친다", "왼쪽·오른쪽 자식에게 \\"l~r 에 v 더하기\\" 를 시킨다"]', NULL, '통째로 덮이면 값과 표시만 고치고 바로 끝납니다. 표시를 먼저 내려보내지 않으면 마지막에 두 자식을 합칠 때 밀려 있던 더하기가 빠져 자기 값이 틀립니다. 물을 때도 내려가기 전에 표시를 먼저 내립니다.', '[1, 0, 3, 2]', NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1331 AND order_index = 8);
