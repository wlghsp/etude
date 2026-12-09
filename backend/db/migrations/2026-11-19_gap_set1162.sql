-- 세트 1162. 여러 번 실행해도 안전하다 (NOT EXISTS 가드). 원본: scripts/content-gen 의 세트 정의(502~504 는 gen_pilot_sets.py, 그 밖은 new_sets/set1162.py). 새 설치는 02_content_snapshot.sql. docs/specs/spec_pilot_gap_sets.md
INSERT INTO quest_set (id, title, description, sandbox_type, category)
SELECT 1162, '그래프: 의존 관계와 네트워크를 따라가기, 영향 범위와 최소 홉', '서비스 의존, 호스트 연결처럼 "무엇이 무엇과 이어져 있나"를 그래프로 보고 따라가는 법을 익힙니다. 인접 리스트, 방문 집합, 너비 우선 탐색(BFS)으로 최소 단계 구하기, 진입 차수로 시작 순서 정하기와 순환 찾기, 가중치가 있을 때의 차이를 다루고, 터미널에서 어떤 서비스가 죽을 때 영향을 받는 서비스 전부와 bastion 에서 대상 호스트까지의 최소 홉을 구합니다.', 'linux', '알고리즘'
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest_set WHERE id = 1162);
UPDATE quest_set SET display_order = 130, unit_id = (SELECT id FROM unit WHERE id = 136), icon = '🕸️' WHERE id = 1162;
ALTER TABLE quest_set ADD COLUMN IF NOT EXISTS use_case VARCHAR(255) NULL;
UPDATE quest_set SET use_case = '장애가 어디까지 번지는지, 어떤 순서로 띄워야 하는지, 몇 번 건너야 닿는지를 의존 목록과 연결 목록만으로 정확히 계산할 수 있어요.' WHERE id = 1162;

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1162, 1, '최소 몇 번 건너가나', '호스트 연결 목록(모든 연결의 비용이 같음)에서 bastion 부터 db 서버까지 **가장 적은 홉 수**를 구하려 합니다. 알맞은 방법은 무엇일까요?', '가까운 것부터 차례로 퍼져 나가면 처음 닿은 순간이 곧 최소입니다.', NULL, NULL, '[]', 'choice', '["스택으로 깊이 우선 탐색(DFS)", "큐로 너비 우선 탐색(BFS)", "이름순으로 정렬해 훑기", "아무 경로나 찾아 그 길이 쓰기"]', 1, 'BFS 는 거리 1 인 곳을 모두 본 다음 거리 2 로 넘어가므로 처음 닿은 때의 단계 수가 최소입니다. DFS 는 한 방향으로 깊이 먼저 들어가 처음 찾은 길이 최소라는 보장이 없고, 이름 정렬은 연결과 상관없으며, 아무 경로는 돌아가는 길일 수 있습니다. 연결마다 비용(지연)이 다르면 BFS 대신 다익스트라를 씁니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1162 AND order_index = 1);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1162, 2, '방문 표시를 빼먹으면', '서비스 의존을 따라가는 코드에서 **방문한 서비스를 기록하지 않았습니다**. `a` 는 `b` 에, `b` 는 `a` 에 기대는 의존이 하나 있을 때 무슨 일이 생길까요?', '`a` 에서 `b` 로, `b` 에서 다시 `a` 로 가면?', NULL, NULL, '[]', 'choice', '["둘 사이를 끝없이 오가며 멈추지 않는다", "두 서비스를 건너뛰고 끝난다", "순환이 있으면 파이썬이 알아서 멈춘다", "결과가 이름순으로 바뀐다"]', 0, '그래프에는 순환이 있을 수 있어 방문 집합이 없으면 같은 곳을 계속 돕니다(스택·큐가 끝없이 커지거나 재귀가 RecursionError). `visited` 에 넣고, 넣을 때(또는 꺼낼 때) 이미 본 것은 건너뜁니다. 트리와 달리 그래프에서는 방문 표시가 필수입니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1162 AND order_index = 2);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1162, 3, '시작 순서를 정할 수 없다', '"먼저 떠야 하는 서비스 → 나중 서비스" 의존으로 시작 순서를 정합니다. 진입 차수(나를 기다리게 하는 의존 수)가 0 인 것부터 하나씩 빼 나갔는데, **모든 서비스를 빼기 전에** 진입 차수 0 인 것이 없어졌습니다. 무엇을 뜻할까요?', '남은 서비스들은 서로를 기다리고 있습니다.', NULL, NULL, '[]', 'choice', '["남은 서비스는 아무 순서로 띄워도 된다", "진입 차수를 잘못 셌을 뿐 순서는 이미 완성됐다", "서비스 이름이 겹친다", "남은 서비스들 사이에 순환 의존이 있다"]', 3, '남은 서비스가 모두 진입 차수 1 이상이면 서로가 서로를 기다리는 순환이 있다는 뜻입니다. 이 방법(칸 알고리즘)은 순서를 만들면서 순환도 함께 찾아냅니다. `graphlib.TopologicalSorter` 는 이때 `CycleError` 를 냅니다. 남은 것을 아무 순서로 띄우면 의존이 깨집니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1162 AND order_index = 3);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1162, 4, '인접 리스트와 인접 행렬', '호스트 10만 대, 연결 30만 개인 네트워크를 메모리에 담습니다. 인접 행렬(호스트×호스트 표) 대신 인접 리스트(호스트마다 이웃 목록)를 쓰는 이유로 알맞은 것은 무엇일까요?', '표의 칸 수와 실제 연결 수를 비교해 보세요.', NULL, NULL, '[]', 'choice', '["리스트가 \\"두 호스트가 이어졌나?\\"를 항상 더 빨리 답한다", "행렬로는 BFS 를 할 수 없다", "행렬은 연결이 적어도 100억 칸이 든다", "리스트는 방향이 있는 연결을 담지 못한다"]', 2, '행렬은 연결이 적어도 N² 칸(10만² = 100억)을 차지합니다. 리스트는 O(N + E) 라 연결이 드문 실제 네트워크에 맞습니다. 대신 "이어졌나?" 질문은 행렬이 O(1) 이라 빠르고(리스트도 이웃을 집합으로 두면 O(1)), 행렬로도 BFS 는 되며, 리스트는 한쪽 방향만 넣으면 방향 그래프가 됩니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1162 AND order_index = 4);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1162, 5, '지연이 다른 연결', '연결마다 지연(ms)이 다릅니다. bastion 에서 db 까지 **지연 합이 가장 작은** 경로를 찾으려고 BFS 로 홉 수가 가장 적은 경로를 골랐습니다. 무엇이 문제일까요?', '홉 2개짜리 길과 홉 3개짜리 길의 지연을 생각해 보세요.', NULL, NULL, '[]', 'choice', '["문제없다, 홉이 적으면 지연도 늘 작다", "홉이 적어도 지연 합은 더 클 수 있다", "BFS 는 지연이 있으면 끝나지 않는다", "DFS 로 바꾸면 지연이 가장 작은 길이 나온다"]', 1, '홉 2개가 각 50ms 면 100ms, 홉 3개가 각 5ms 면 15ms 입니다. 가중치가 있으면 지금까지 합이 가장 작은 곳부터 꺼내는 다익스트라(힙 사용)를 씁니다. BFS 는 가중치가 모두 같을 때만 최소를 보장합니다. DFS 는 최소를 보장하지 않습니다. 지연이 음수인 연결은 없다는 것이 다익스트라의 전제입니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1162 AND order_index = 5);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1162, 6, '이웃 목록 만들기', '`a b` 꼴 연결 줄로 인접 리스트를 만듭니다. 처음 보는 호스트도 바로 `append` 할 수 있게 빈칸을 고르세요.', '없는 키를 꺼내면 빈 리스트를 만들어 주는 사전입니다.', NULL, NULL, '[]', 'fill', '["list", "set()", "dict", "[]"]', NULL, '`defaultdict(list)` 는 없는 키를 처음 꺼낼 때 `list()` 를 불러 빈 리스트를 넣어 줍니다. 인자는 **부를 수 있는 것**(함수·클래스)이어야 해서 `[]` 나 `set()` 처럼 이미 만든 값을 주면 TypeError 입니다. `dict` 는 빈 사전이 생겨 `append` 가 없습니다. 연결이 양방향이면 양쪽에 다 넣습니다.', '[0]', 'from collections import defaultdict
graph = defaultdict({0})
for a, b in links:
    graph[a].append(b)
    graph[b].append(a)', NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1162 AND order_index = 6);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1162, 7, '지연이 가장 작은 곳부터', '다익스트라에서 지금까지 지연 합이 가장 작은 호스트를 꺼냅니다. 빈칸을 고르세요.', '힙에서 가장 작은 원소를 꺼내는 함수입니다.', NULL, NULL, '[]', 'fill', '["heappop", "heappush", "nsmallest", "heapify"]', NULL, '`heappop` 은 힙에서 가장 작은 `(지연, 호스트)` 를 꺼냅니다(O(log N)). `heappush` 는 넣기, `nsmallest` 는 꺼내지 않고 목록을 만들며, `heapify` 는 리스트를 힙으로 바꾸기만 합니다. 같은 호스트가 더 큰 지연으로 다시 꺼내지면 이미 확정된 것이니 건너뜁니다.', '[0]', 'import heapq
d, host = heapq.{0}(pq)', NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1162 AND order_index = 7);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1162, 8, '진입 차수로 시작 순서 만들기', '"먼저 → 나중" 의존 목록으로 서비스 시작 순서를 만드는 칸 알고리즘입니다. 순서대로 놓으세요.', '세고, 시작점을 모으고, 하나씩 빼며 이웃을 풀어 주고, 마지막에 다 뺐는지 봅니다.', NULL, NULL, '[]', 'order', '["큐에서 하나 꺼내 순서에 붙이고, 그것을 기다리던 서비스의 진입 차수를 1 줄여 0 이 되면 큐에 넣는다", "서비스마다 진입 차수(기다리는 의존 수)를 센다", "순서에 든 서비스가 전체보다 적으면 순환이 있다고 알린다", "진입 차수가 0 인 서비스를 모두 큐에 넣는다", "위 과정을 큐가 빌 때까지 되풀이한다"]', NULL, '진입 차수를 세고 → 0 인 것을 큐에 넣고 → 하나 꺼내 순서에 붙이며 기다리던 쪽을 풀어 주고 → 큐가 빌 때까지 되풀이한 뒤 → 다 못 뺐으면 순환입니다. 전체 O(N + E) 입니다. `tsort` 명령과 `graphlib.TopologicalSorter` 가 하는 일이 이것입니다.', '[1, 3, 0, 4, 2]', NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1162 AND order_index = 8);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1162, 9, '죽은 서비스의 영향 범위', '`/root/algo/deps.txt` 의 줄 모양은 `order-api: auth-svc cache-svc` 이고, 콜론 앞 서비스가 뒤의 서비스들에 **기댄다**는 뜻입니다(기대는 것이 없으면 콜론 뒤가 비어 있음). 서로 기대는 순환도 있을 수 있습니다.

`/root/algo/target.txt` 의 서비스가 죽었을 때 **직접이든 건너서든 영향을 받는 서비스 전부**(죽은 서비스 자신은 빼고)를 이름순으로 한 줄에 하나씩 `/tmp/impact.txt` 에 적으세요.', '"누가 X 에 기대나"를 알아야 하니 화살표를 거꾸로 한 사전(`의존 대상 → 기대는 서비스 목록`)을 만들고, X 에서 시작해 스택이나 큐로 따라가세요. 방문 집합이 없으면 순환에서 멈추지 않습니다. `grep -w X` 한 번으로는 직접 기대는 서비스만 나옵니다.', 'python3 - <<''EOF'' > /tmp/impact.txt
from collections import defaultdict
rev = defaultdict(list)
for line in open(''/root/algo/deps.txt''):
    svc, _, rest = line.partition('':'')
    for d in rest.split():
        rev[d].append(svc.strip())
x = open(''/root/algo/target.txt'').read().strip()
seen, stack = {x}, [x]
while stack:
    for m in rev[stack.pop()]:
        if m not in seen:
            seen.add(m)
            stack.append(m)
seen.discard(x)
print(''\\n''.join(sorted(seen)))
EOF
cat /tmp/impact.txt

# 의존 목록은 ''내가 기대는 것'' 방향이라, 영향 범위는 화살표를 뒤집어 따라간다
# 스택이면 DFS, 큐면 BFS 이고 ''전부 찾기''에는 어느 쪽이든 같다. 방문 집합이 순환을 막는다', '["sh", "-c", "rm -f /root/algo/deps.txt /root/algo/target.txt /tmp/impact.txt /var/tmp/.lab_impact && mkdir -p /root/algo && echo aW1wb3J0IHJhbmRvbQpyID0gcmFuZG9tLlJhbmRvbSgpCndvcmRzID0gWydhdXRoJywgJ3VzZXInLCAnb3JkZXInLCAncGF5JywgJ2NhcnQnLCAnc2VhcmNoJywgJ21haWwnLCAncHVzaCcsICdjZG4nLCAnbG9nJywgJ21ldHJpYycsICdxdWV1ZScsICdjYWNoZScsICdkYicsICdmaWxlJywgJ2ltZycsICdnZW8nLCAncHJvbW8nLCAncmV2aWV3JywgJ3N0b2NrJ10KbmFtZXMgPSBbXQpmb3IgdyBpbiB3b3JkczoKICAgIGZvciBzIGluICgnYXBpJywgJ3N2YycsICd3b3JrZXInLCAnYmF0Y2gnKToKICAgICAgICBuYW1lcy5hcHBlbmQoZid7d30te3N9JykKci5zaHVmZmxlKG5hbWVzKQpuYW1lcyA9IG5hbWVzWzo3MF0KZGVwcyA9IHtuOiBzZXQoKSBmb3IgbiBpbiBuYW1lc30KZm9yIGksIG4gaW4gZW51bWVyYXRlKG5hbWVzKToKICAgIGlmIGkgPT0gMDoKICAgICAgICBjb250aW51ZQogICAgZm9yIGQgaW4gci5zYW1wbGUobmFtZXNbOmldLCBtaW4oaSwgci5yYW5kaW50KDAsIDMpKSk6CiAgICAgICAgZGVwc1tuXS5hZGQoZCkKIyDsiJztmZgg7ZWY64KYKOyEnOuhnCDquLDrjIDripQg65GQIOyEnOu5hOyKpCnrpbwg64Sj64qU64ukOiDrsKnrrLgg7ZGc7IucIOyXhuydtCDrlLDrnbzqsIDrqbQg64Gd64KY7KeAIOyViuuKlOuLpAphLCBiID0gci5zYW1wbGUobmFtZXNbMjA6XSwgMikKZGVwc1thXS5hZGQoYik7IGRlcHNbYl0uYWRkKGEpCmxpbmVzID0gW2Yne259OiAnICsgJyAnLmpvaW4oc29ydGVkKGRlcHNbbl0pKSBmb3IgbiBpbiBuYW1lc10Kci5zaHVmZmxlKGxpbmVzKQpvcGVuKCcvcm9vdC9hbGdvL2RlcHMudHh0JywgJ3cnKS53cml0ZSgnXG4nLmpvaW4obC5yc3RyaXAoKSBmb3IgbCBpbiBsaW5lcykgKyAnXG4nKQpyZXYgPSB7bjogW10gZm9yIG4gaW4gbmFtZXN9CmZvciBuIGluIG5hbWVzOgogICAgZm9yIGQgaW4gZGVwc1tuXToKICAgICAgICByZXZbZF0uYXBwZW5kKG4pCmRlZiBoaXQoeCk6CiAgICBzZWVuLCBzdCA9IHt4fSwgW3hdCiAgICB3aGlsZSBzdDoKICAgICAgICBmb3IgbSBpbiByZXZbc3QucG9wKCldOgogICAgICAgICAgICBpZiBtIG5vdCBpbiBzZWVuOgogICAgICAgICAgICAgICAgc2Vlbi5hZGQobSk7IHN0LmFwcGVuZChtKQogICAgc2Vlbi5kaXNjYXJkKHgpCiAgICByZXR1cm4gc2VlbgpjYW5kID0gW24gZm9yIG4gaW4gbmFtZXMgaWYgOCA8PSBsZW4oaGl0KG4pKSA8PSAzMF0KeCA9IHIuY2hvaWNlKGNhbmQpIGlmIGNhbmQgZWxzZSBtYXgobmFtZXMsIGtleT1sYW1iZGEgbjogbGVuKGhpdChuKSkpCm9wZW4oJy9yb290L2FsZ28vdGFyZ2V0LnR4dCcsICd3Jykud3JpdGUoeCArICdcbicpCm9wZW4oJy92YXIvdG1wLy5sYWJfaW1wYWN0JywgJ3cnKS53cml0ZSgnJy5qb2luKGYne219XG4nIGZvciBtIGluIHNvcnRlZChoaXQoeCkpKSkK | base64 -d > /var/tmp/.lab_gen.py && python3 /var/tmp/.lab_gen.py; rc=$?; rm -f /var/tmp/.lab_gen.py; exit $rc"]', '["sh", "-c", "( [ -s /var/tmp/.lab_impact ] && [ \\"$(sed \\"s/[ \\\\t]*$//\\" /tmp/impact.txt 2>/dev/null | grep .)\\" = \\"$(grep . /var/tmp/.lab_impact)\\" ] )"]', 'terminal', NULL, NULL, NULL, NULL, NULL, '[{"label": "영향을 받는 서비스 목록이 맞다", "cmd": ["sh", "-c", "[ -s /var/tmp/.lab_impact ] && [ \\"$(sed \\"s/[ \\\\t]*$//\\" /tmp/impact.txt 2>/dev/null | grep .)\\" = \\"$(grep . /var/tmp/.lab_impact)\\" ]"]}]', '[{"title": "Python 문서: collections.deque", "url": "https://docs.python.org/3/library/collections.html#collections.deque"}, {"title": "Python 문서: graphlib", "url": "https://docs.python.org/3/library/graphlib.html"}]'
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1162 AND order_index = 9);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1162, 10, 'bastion 에서 최소 몇 홉', '`/root/algo/links.txt` 는 호스트 사이 연결 목록입니다. 줄 모양은 `host-012 host-047` 이고 **양방향**입니다. 대상 호스트 이름은 `/root/algo/hops_target.txt` 에 있습니다.

`bastion` 에서 대상까지 **가장 적게 건너는 연결 수**를 `/tmp/hops.txt` 에 적으세요(숫자만).', '양쪽 방향으로 인접 리스트를 만들고, `bastion` 을 거리 0 으로 큐에 넣어 BFS 하세요. 처음 방문할 때 `거리[이웃] = 거리[지금] + 1` 로 정하고, 이미 거리가 있는 곳은 다시 넣지 않습니다. 스택(DFS)으로 처음 찾은 길이는 최소가 아닐 수 있습니다.', 'python3 - <<''EOF'' > /tmp/hops.txt
from collections import defaultdict, deque
g = defaultdict(list)
for line in open(''/root/algo/links.txt''):
    a, b = line.split()
    g[a].append(b)
    g[b].append(a)
t = open(''/root/algo/hops_target.txt'').read().strip()
dist = {''bastion'': 0}
q = deque([''bastion''])
while q:
    u = q.popleft()
    for v in g[u]:
        if v not in dist:
            dist[v] = dist[u] + 1
            q.append(v)
print(dist[t])
EOF
cat /tmp/hops.txt

# 큐에서 꺼내는 순서가 거리 순서라, 처음 정한 거리가 최소다. 전체 O(호스트 + 연결)
# 대상에 닿은 순간 멈춰도 된다. traceroute 가 보여 주는 실제 경로는 라우팅 정책이 정하므로 이 최소와 다를 수 있다', '["sh", "-c", "rm -f /root/algo/links.txt /root/algo/hops_target.txt /tmp/hops.txt /var/tmp/.lab_hops && mkdir -p /root/algo && echo aW1wb3J0IHJhbmRvbSwgY29sbGVjdGlvbnMKciA9IHJhbmRvbS5SYW5kb20oKQpob3N0cyA9IFsnYmFzdGlvbiddICsgW2YnaG9zdC17aTowM2R9JyBmb3IgaSBpbiByYW5nZSgxLCAyMDApXQplZGdlcyA9IHNldCgpCmZvciBpIGluIHJhbmdlKDEsIGxlbihob3N0cykpOgogICAgaiA9IHIucmFuZHJhbmdlKG1heCgwLCBpIC0gNiksIGkpCiAgICBlZGdlcy5hZGQodHVwbGUoc29ydGVkKChob3N0c1tpXSwgaG9zdHNbal0pKSkpCmZvciBfIGluIHJhbmdlKDQwKToKICAgIGEsIGIgPSByLnNhbXBsZShob3N0cywgMikKICAgIGVkZ2VzLmFkZCh0dXBsZShzb3J0ZWQoKGEsIGIpKSkpCmVsID0gW2Yne2F9IHtifScgaWYgci5yYW5kb20oKSA8IDAuNSBlbHNlIGYne2J9IHthfScgZm9yIGEsIGIgaW4gZWRnZXNdCnIuc2h1ZmZsZShlbCkKb3BlbignL3Jvb3QvYWxnby9saW5rcy50eHQnLCAndycpLndyaXRlKCdcbicuam9pbihlbCkgKyAnXG4nKQpnID0gY29sbGVjdGlvbnMuZGVmYXVsdGRpY3QobGlzdCkKZm9yIGEsIGIgaW4gZWRnZXM6CiAgICBnW2FdLmFwcGVuZChiKTsgZ1tiXS5hcHBlbmQoYSkKZGlzdCA9IHsnYmFzdGlvbic6IDB9CnEgPSBjb2xsZWN0aW9ucy5kZXF1ZShbJ2Jhc3Rpb24nXSkKd2hpbGUgcToKICAgIHUgPSBxLnBvcGxlZnQoKQogICAgZm9yIHYgaW4gZ1t1XToKICAgICAgICBpZiB2IG5vdCBpbiBkaXN0OgogICAgICAgICAgICBkaXN0W3ZdID0gZGlzdFt1XSArIDE7IHEuYXBwZW5kKHYpCmZhciA9IG1heChkaXN0LnZhbHVlcygpKQp0ID0gci5jaG9pY2UoW2ggZm9yIGgsIGQgaW4gZGlzdC5pdGVtcygpIGlmIGQgPj0gbWF4KDQsIGZhciAtIDMpXSkKb3BlbignL3Jvb3QvYWxnby9ob3BzX3RhcmdldC50eHQnLCAndycpLndyaXRlKHQgKyAnXG4nKQpvcGVuKCcvdmFyL3RtcC8ubGFiX2hvcHMnLCAndycpLndyaXRlKGYne2Rpc3RbdF19XG4nKQo= | base64 -d > /var/tmp/.lab_gen.py && python3 /var/tmp/.lab_gen.py; rc=$?; rm -f /var/tmp/.lab_gen.py; exit $rc"]', '["sh", "-c", "( [ -s /var/tmp/.lab_hops ] && [ \\"$(sed \\"s/[ \\\\t]*$//\\" /tmp/hops.txt 2>/dev/null | grep .)\\" = \\"$(grep . /var/tmp/.lab_hops)\\" ] )"]', 'terminal', NULL, NULL, NULL, NULL, NULL, '[{"label": "최소 홉 수가 맞다", "cmd": ["sh", "-c", "[ -s /var/tmp/.lab_hops ] && [ \\"$(sed \\"s/[ \\\\t]*$//\\" /tmp/hops.txt 2>/dev/null | grep .)\\" = \\"$(grep . /var/tmp/.lab_hops)\\" ]"]}]', '[{"title": "Python 문서: collections.deque", "url": "https://docs.python.org/3/library/collections.html#collections.deque"}, {"title": "Python 문서: graphlib", "url": "https://docs.python.org/3/library/graphlib.html"}]'
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1162 AND order_index = 10);
