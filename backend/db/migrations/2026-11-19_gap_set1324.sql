-- 세트 1324. 여러 번 실행해도 안전하다 (NOT EXISTS 가드). 원본: scripts/content-gen 의 세트 정의(502~504 는 gen_pilot_sets.py, 그 밖은 new_sets/set1324.py). 새 설치는 02_content_snapshot.sql. docs/specs/spec_pilot_gap_sets.md
INSERT INTO quest_set (id, title, description, sandbox_type, category)
SELECT 1324, '최단 경로: BFS·다익스트라·벨만-포드·플로이드, 언제 무엇을 쓸까', '가중치가 없을 때, 양수일 때, 음수가 있을 때, 모든 쌍이 필요할 때 쓰는 최단 경로 알고리즘을 가려 씁니다. 다익스트라가 음수에서 틀리는 까닭, 음수 순환 찾기, 0-1 BFS, 쿠폰처럼 상태를 넓히는 법, A* 의 어림값까지 퀴즈로 익힙니다.', 'linux', '알고리즘'
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest_set WHERE id = 1324);
UPDATE quest_set SET display_order = 208, unit_id = (SELECT id FROM unit WHERE id = 208), icon = '🗺️' WHERE id = 1324;
ALTER TABLE quest_set ADD COLUMN IF NOT EXISTS use_case VARCHAR(255) NULL;
UPDATE quest_set SET use_case = '지연·비용·홉 수처럼 기준이 다른 경로 문제를 보고 알맞은 알고리즘을 고르고, 라우팅 프로토콜이 하는 계산을 이해할 수 있어요.' WHERE id = 1324;

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1324, 1, '어느 것을 쓸까', '장비 10만 대, 링크 30만 개이고 링크마다 지연(ms, **0 이상**)이 다릅니다. 한 장비에서 모든 장비까지 가장 작은 지연을 구합니다. 알맞은 것은 무엇인가요?', '가중치가 서로 다르고 음수는 없습니다. 출발점은 하나입니다.', NULL, NULL, '[]', 'choice', '["큐를 쓰는 BFS", "플로이드-워셜", "링크마다 도는 벨만-포드", "힙을 쓰는 다익스트라"]', 3, '음수가 없고 출발점이 하나면 다익스트라 O(E log V) 입니다. BFS 는 홉 수만 세므로 지연이 다르면 틀립니다. 플로이드-워셜은 V³ = 10¹⁵ 라 불가능하고, 벨만-포드는 맞지만 V × E = 3×10¹⁰ 이라 너무 느립니다. 링크 상태 라우팅(OSPF)이 라우터마다 다익스트라를 돌립니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1324 AND order_index = 1);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1324, 2, '다익스트라가 음수에서 틀리는 이유', '다익스트라는 지금까지 가장 가까운 장비를 꺼내 **그 거리를 확정**합니다. A→B 가 2, A→C 가 3, C→B 가 −2 일 때 무슨 일이 생길까요?', 'B 를 2 로 확정한 뒤에 C 를 거치는 길을 보게 됩니다.', NULL, NULL, '[]', 'choice', '["B 를 1 로 확정하지만 실제로는 2 다", "음수를 만나 끝없이 돈다", "B 를 2 로 확정하지만 실제로는 1 이다", "C 의 거리가 3 에서 1 로 바뀐다"]', 2, 'B(2)가 C(3)보다 먼저 확정되지만 C 를 거치면 3 − 2 = 1 입니다. 다익스트라는 "더 먼 곳을 거쳐 오면 더 가까워질 수 없다" 를 믿고 확정하는데, 음수가 있으면 그 믿음이 깨집니다. 모든 값에 같은 수를 더해 양수로 만드는 것도 틀립니다. 홉이 많은 길이 더 많이 불리해지기 때문입니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1324 AND order_index = 2);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1324, 3, '벨만-포드는 몇 바퀴', '벨만-포드는 모든 링크를 보며 거리를 줄이는 일을 되풀이합니다. 장비가 V 대이고 음수 순환이 없으면 **V − 1 바퀴**면 충분합니다. 이유는 무엇인가요?', '한 바퀴를 돌면 홉이 하나 더 많은 최단 경로까지 맞게 됩니다.', NULL, NULL, '[]', 'choice', '["그래프의 전체 링크 수가 늘 V − 1 개보다 적어서", "최단 경로의 링크 수는 많아야 V − 1 개라서", "한 바퀴에 장비 하나씩 거리가 0 이 돼서", "음수 링크는 많아야 V − 1 개라서"]', 1, '같은 장비를 두 번 지나지 않으니 경로의 링크는 V − 1 개 이하이고, k 바퀴 뒤에는 링크 k 개 이하인 최단 경로가 모두 맞습니다. 그래서 **V 번째 바퀴에도 줄어드는 곳이 있으면** 돌수록 싸지는 음수 순환이 있다는 뜻입니다. 한 바퀴 동안 아무것도 안 줄면 일찍 끝내도 됩니다. 거리 벡터 라우팅(RIP)이 이 방식입니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1324 AND order_index = 3);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1324, 4, '다익스트라의 한 걸음', '장비 u 를 거리 d 로 꺼낸 뒤, 이웃 v 로 가는 길이 **더 짧아질 때만** 고쳐 적고 힙에 넣습니다. 빈칸을 채우세요.', 'u 를 거쳐 v 로 가는 거리와, 지금까지 알고 있는 v 의 거리를 견줍니다. 힙은 출발점에서의 거리 순서로 꺼내야 합니다.', NULL, NULL, '[]', 'fill', '["d + w < dist[v]", "dist[v]", "w < dist[v]", "w", "d + w > dist[v]"]', NULL, '이렇게 더 짧은 길을 찾아 거리를 줄이는 일을 **완화**(relaxation)라고 하고, 벨만-포드와 플로이드-워셜도 같은 비교를 합니다. 힙에 링크 비용 `w` 만 넣으면 출발점에서 먼 장비가 먼저 나와 순서가 틀립니다. 비교·저장·힙을 모두 `w` 로 바꾸면 최소 신장 트리를 만드는 프림이 됩니다. 힙에 남은 옛 거리는 꺼낼 때 버립니다.', '[0, 1]', 'for v, w in links[u]:
    if {0}:
        dist[v] = d + w
        heappush(heap, ({1}, v))', NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1324 AND order_index = 4);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1324, 5, '모든 쌍의 지연표', '장비 200대 사이 **모든 쌍**의 최소 지연표가 필요합니다. 플로이드-워셜의 세 겹 반복에서 **가장 바깥** 반복은 무엇이어야 할까요?', '"1번부터 k 번 장비까지만 거쳐 갈 수 있을 때" 의 답을 k 를 늘리며 고칩니다.', NULL, NULL, '[]', 'choice', '["출발 장비 i", "도착 장비 j", "셋 중 어느 것이든 같다", "거쳐 가는 장비 k"]', 3, 'k 를 바깥에 두면 "k 까지만 거쳐 가도 될 때의 최단" 이 차례로 완성됩니다. i 나 j 를 바깥에 두면 아직 완성되지 않은 값을 써서 틀린 답이 나올 수 있습니다. O(V³) 이라 200대면 800만 번으로 충분하고, 음수 링크도 됩니다(음수 순환만 없으면). 끝난 뒤 `dist[i][i] < 0` 이면 음수 순환이 있습니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1324 AND order_index = 5);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1324, 6, '0-1 BFS 의 덱 속', '링크 비용이 0 과 1 뿐이면 힙 대신 **덱**을 씁니다(비용 0 으로 간 곳은 앞에, 1 로 간 곳은 뒤에). 지금 꺼낸 장비의 거리가 d 일 때, 덱에 남아 있는 거리들에 대해 늘 맞는 것은 무엇인가요?', '앞에 넣는 것은 거리 d, 뒤에 넣는 것은 거리 d + 1 입니다.', NULL, NULL, '[]', 'choice', '["모두 d 와 같은 값이다", "0 과 1 두 가지 값뿐이다", "d 와 d + 1 뿐이고 d 가 앞쪽에 있다", "순서 없이 섞여 있어 최솟값을 찾아야 한다"]', 2, '그래서 앞에서 꺼내기만 해도 늘 가장 가까운 장비가 나오고, 힙이 하던 일을 O(1) 에 대신합니다. 전체 O(V + E) 입니다. 비용이 0, 1, 2 처럼 늘면 이 성질이 깨져 거리마다 통을 두는 방법(다이얼)이나 힙을 씁니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1324 AND order_index = 6);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1324, 7, '쿠폰 한 장이 있을 때', '경로에서 링크 하나를 골라 비용을 **절반**으로 만드는 쿠폰이 한 장 있습니다. 가장 싼 경로를 다익스트라로 정확히 구하려면 어떻게 할까요?', '같은 거점에 있어도 쿠폰을 썼는지 안 썼는지에 따라 앞으로의 비용이 다릅니다.', NULL, NULL, '[]', 'choice', '["최단 경로를 구한 뒤 그중 가장 비싼 링크를 깎는다", "(거점, 쿠폰을 썼는지)를 한 상태로 보고 돌린다", "모든 링크를 미리 절반으로 깎고 돌린다", "가장 비싼 링크부터 하나씩 지우며 돌린다"]', 1, '거점마다 "안 씀" 과 "씀" 두 칸을 두면 거점 2V 개, 링크 3E 개인 보통 그래프가 됩니다. 원래 최단 경로의 비싼 링크를 깎는 방법은, 쿠폰을 쓰면 더 싸지는 **다른 길**을 놓칩니다. 앞으로의 선택에 영향을 주는 정보(남은 쿠폰, 남은 연료, 시각)를 상태에 넣는 것이 최단 경로 응용의 핵심입니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1324 AND order_index = 7);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1324, 8, 'A* 로 목적지만 빨리 찾기', 'A* 는 다익스트라에 **목적지까지 남은 거리의 어림값** h 를 더해 목적지 쪽부터 봅니다. 지도에서 직선거리를 h 로 쓸 때, 한 번의 과정을 순서대로 놓으세요.', '힙은 (지금까지 온 거리 g + 어림값 h) 가 작은 것부터 꺼냅니다. h 가 실제보다 크지 않아야 답이 맞습니다.', NULL, NULL, '[]', 'order', '["꺼낸 곳이 목적지면 그때의 g 를 답하고 끝낸다", "작아진 이웃은 새 g 에 그 이웃의 h 를 더해 힙에 넣고, 다시 꺼내기로 돌아간다", "아니면 이웃마다 지금 g + 길 비용이 알던 것보다 작은지 본다", "힙에서 g + h 가 가장 작은 곳을 꺼낸다", "출발지를 g = 0 으로 하고 g + h 와 함께 힙에 넣는다"]', NULL, '목적지인지는 **꺼낼 때** 확인해야 합니다. 이웃으로 처음 보였을 때 끝내면 더 싼 길이 남아 있을 수 있습니다. h 가 0 이면 다익스트라와 같고, 실제 남은 거리보다 크게 어림하면 빠를 수는 있어도 최단이 아닐 수 있습니다. 직선거리는 실제 길보다 길 수 없어 안전한 어림값입니다.', '[4, 3, 0, 2, 1]', NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1324 AND order_index = 8);
