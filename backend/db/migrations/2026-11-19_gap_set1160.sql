-- 세트 1160. 여러 번 실행해도 안전하다 (NOT EXISTS 가드). 원본: scripts/content-gen 의 세트 정의(502~504 는 gen_pilot_sets.py, 그 밖은 new_sets/set1160.py). 새 설치는 02_content_snapshot.sql. docs/specs/spec_pilot_gap_sets.md
INSERT INTO quest_set (id, title, description, sandbox_type, category)
SELECT 1160, '스택과 큐: 짝 맞추기, 되돌리기, 순서대로 처리하기, 깊은 재귀를 반복문으로', '나중에 넣은 것을 먼저 꺼내는 스택과 먼저 넣은 것을 먼저 꺼내는 큐를 언제 쓰는지 익힙니다. 괄호 짝 맞추기, 뒤로·앞으로 가기, 스레드 사이의 작업 큐, 재귀 깊이 한계를 스택으로 바꾸는 법을 다루고, 터미널에서는 설정 파일의 짝이 안 맞는 중괄호와 호출 추적 로그의 가장 깊은 호출 경로를 찾습니다.', 'linux', '알고리즘'
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest_set WHERE id = 1160);
UPDATE quest_set SET display_order = 110, unit_id = (SELECT id FROM unit WHERE id = 135), icon = '📚' WHERE id = 1160;
ALTER TABLE quest_set ADD COLUMN IF NOT EXISTS use_case VARCHAR(255) NULL;
UPDATE quest_set SET use_case = '설정 파일의 어긋난 괄호, 호출 추적에서 어디까지 들어갔는지, 작업을 들어온 순서대로 처리하기를 도구 없이도 정확히 다룰 수 있어요.' WHERE id = 1160;

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1160, 1, '스택일까 큐일까', '다음 중 **큐(먼저 들어온 것을 먼저 처리)** 가 알맞은 것은 무엇일까요?', '들어온 순서를 지켜야 공정한 것은 무엇일까요?', NULL, NULL, '[]', 'choice', '["편집기에서 마지막에 한 작업부터 되돌리는 실행 취소", "설정 파일에서 가장 최근에 연 블록부터 닫히는지 확인하기", "함수가 끝나면 자기를 부른 함수로 돌아가기", "배포 요청을 들어온 순서대로 하나씩 처리하는 작업 대기열"]', 3, '대기열은 먼저 온 요청을 먼저 처리해야 하니 큐입니다. 실행 취소, 괄호 짝, 함수 호출은 모두 "가장 최근 것부터" 처리하는 스택입니다. 파이썬에서 큐는 `collections.deque`(또는 스레드 사이라면 `queue.Queue`), 스택은 리스트의 `append`·`pop` 입니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1160 AND order_index = 1);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1160, 2, '뒤로 가기와 앞으로 가기', '브라우저 기록을 "뒤로" 스택과 "앞으로" 스택 두 개로 관리합니다. A → B → C 를 연 뒤 **뒤로 두 번** 가서 A 에 있다가 **새 페이지 D** 를 열었습니다. 이제 "앞으로" 스택은 어떻게 돼야 할까요?', '새 페이지를 연 뒤에도 C 로 "앞으로" 갈 수 있다면 이상하지 않을까요?', NULL, NULL, '[]', 'choice', '["그대로 [C, B] 를 둔다", "D 를 넣는다", "비운다", "A 를 넣는다"]', 2, '뒤로 가면 지금 페이지를 "앞으로" 스택에 넣고, 새 페이지를 열면 갈라진 미래가 사라지므로 "앞으로" 스택을 비웁니다. 지금 페이지 A 는 "뒤로" 스택에 들어가고 D 가 지금 페이지가 됩니다. 편집기의 실행 취소/다시 실행도 같은 규칙이라, 되돌린 뒤 새로 고치면 다시 실행할 것이 사라집니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1160 AND order_index = 2);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1160, 3, '개수만 세면 안 되는 이유', '괄호 문자열이 맞는지 보려고 여는 괄호와 닫는 괄호의 **개수만** 비교했습니다. 이 방법이 맞다고 잘못 판단하는 입력은 무엇일까요?', '개수는 같지만 순서나 종류가 어긋난 경우를 찾으세요.', NULL, NULL, '[]', 'choice', '["`{[]}`", "`{[}]`", "`{[]`", "`[]}`"]', 1, '`{[}]` 는 여는 것 둘, 닫는 것 둘로 개수는 같지만 `[` 가 닫히기 전에 `}` 가 와서 틀린 문자열입니다. 스택에 여는 괄호를 넣고 닫는 괄호가 오면 맨 위와 종류가 맞는지 확인해야 잡힙니다. `{[]}` 는 맞는 문자열이고, `{[]` 와 `[]}` 는 개수가 달라 개수 비교로도 틀렸다고 나옵니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1160 AND order_index = 3);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1160, 4, '깊은 재귀가 멈춘다', '디렉터리 크기를 재귀 함수로 더하는 스크립트가 하위 폴더가 수천 단계로 깊은 곳에서 `RecursionError` 로 멈춥니다. 가장 알맞은 고침은 무엇일까요?', '함수 호출도 결국 스택에 쌓입니다. 그 스택을 직접 들고 있으면?', NULL, NULL, '[]', 'choice', '["직접 만든 리스트 스택에 디렉터리를 넣고 꺼내는 반복문으로 바꾼다", "`sys.setrecursionlimit(10**9)` 로 한도를 크게 올린다", "재귀 함수를 두 개로 나눠 번갈아 부른다", "`try` 로 `RecursionError` 를 잡고 무시한다"]', 0, '파이썬은 호출 깊이를 기본 약 1000 으로 막습니다. 할 일을 리스트 스택에 넣고 `while stack:` 으로 꺼내면 깊이 제한이 없고 메모리만 씁니다. 한도를 무작정 올리면 C 스택이 넘쳐 프로세스가 죽을 수 있고, 함수를 나눠도 깊이는 같으며, 오류를 무시하면 크기가 틀립니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1160 AND order_index = 4);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1160, 5, '스레드 사이의 작업 큐', '수집 스레드가 작업을 넣고 처리 스레드 4개가 꺼내 갑니다. 큐가 비면 처리 스레드는 기다려야 합니다. 가장 알맞은 것은 무엇일까요?', '여러 스레드가 동시에 넣고 빼도 안전하고, 빌 때 기다려 주는 것이 필요합니다.', NULL, NULL, '[]', 'choice', '["전역 리스트에 `append`·`pop(0)` 하고 비면 `sleep(1)` 후 다시 본다", "`collections.deque` 를 쓰고 비면 바로 다시 `popleft` 를 시도한다", "작업마다 파일을 하나씩 만들고 처리 스레드가 디렉터리를 훑는다", "`queue.Queue` 의 `put`·`get` (비면 `get` 이 기다림)"]', 3, '`queue.Queue` 는 안에 잠금이 있어 스레드 사이에 안전하고, `get()` 은 빌 때 깨어날 때까지 기다리며 `maxsize` 로 넣는 쪽을 늦출 수도 있습니다. 리스트와 `sleep` 은 지연과 경쟁 조건이 생기고, 덱만으로는 기다리기가 없어 빈 덱에서 계속 도는 바쁜 대기가 되며, 파일은 같은 작업을 두 스레드가 집을 수 있습니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1160 AND order_index = 5);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1160, 6, '맨 위를 보기만 하기', '리스트 `stack` 을 스택으로 씁니다. 꺼내지 않고 **맨 위 값만 확인**하려고 합니다. 빈칸을 고르세요.', '리스트의 끝에 넣고 끝에서 꺼냅니다. 끝을 가리키는 위치는?', NULL, NULL, '[]', 'fill', '["-1", "0", "len(stack)", "1"]', NULL, '`append`·`pop` 이 리스트 끝에서 일어나므로 맨 위는 `stack[-1]` 입니다. `stack[0]` 은 가장 먼저 넣은 바닥, `stack[len(stack)]` 은 범위 밖이라 IndexError, `stack[1]` 은 아래서 두 번째입니다. `stack and` 로 빈 스택을 먼저 걸러야 IndexError 가 나지 않습니다.', '[0]', 'if stack and stack[{0}] == "{{":
    stack.pop()', NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1160 AND order_index = 6);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1160, 7, '빌 때까지 기다리며 꺼내기', '`queue.Queue` 에서 작업을 하나 꺼내되, 5초 동안 아무것도 안 오면 `queue.Empty` 예외가 나게 하려 합니다. 빈칸을 고르세요.', '`put` 의 짝입니다.', NULL, NULL, '[]', 'fill', '["get", "pop", "popleft", "take"]', NULL, '`Queue.get(timeout=5)` 은 최대 5초 기다리고 그래도 비었으면 `queue.Empty` 를 냅니다. `timeout` 없이 부르면 올 때까지 계속 기다립니다. `pop`·`popleft` 는 리스트·덱의 메서드이고 `take` 는 없습니다.', '[0]', 'job = q.{0}(timeout=5)', NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1160 AND order_index = 7);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1160, 8, '재귀 없이 디렉터리 크기 더하기', '재귀 함수 대신 스택으로 디렉터리 아래 모든 파일 크기를 더합니다. 순서대로 놓으세요.', '시작점을 넣고, 꺼내고, 처리하고, 빌 때까지 반복합니다.', NULL, NULL, '[]', 'order', '["꺼낸 디렉터리의 파일 크기는 합계에 더하고, 하위 디렉터리는 스택에 넣는다", "시작 디렉터리를 스택에 넣는다", "스택이 빌 때까지 꺼내기부터 되풀이한다", "스택에서 디렉터리 하나를 꺼낸다"]', NULL, '시작점을 넣고 → 하나 꺼내 → 그 안의 파일은 더하고 하위 디렉터리는 넣고 → 빌 때까지 되풀이합니다. 재귀 호출이 하던 "나중에 돌아올 곳 기억"을 스택이 대신합니다. 스택 대신 큐를 쓰면 얕은 곳부터 넓게 훑는 순서(너비 우선)가 되고, 합계는 같습니다.', '[1, 3, 0, 2]', NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1160 AND order_index = 8);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1160, 9, '설정 파일에서 짝이 안 맞는 중괄호 찾기', '`/root/algo/site.conf` 는 nginx 꼴로 블록이 중첩된 설정 파일인데, 중괄호 하나가 어긋나 있습니다. `#` 뒤는 주석이라 그 안의 괄호는 세지 않습니다.

어긋난 줄 번호(1부터)를 `/tmp/unmatched.txt` 에 적으세요(숫자만).

- 짝이 없는 `}` 가 나오면 그 `}` 의 줄
- 끝까지 읽었는데 닫히지 않은 `{` 가 남으면 그중 **가장 먼저 연** `{` 의 줄', '줄마다 `#` 앞까지만 보고, `{` 면 줄 번호를 스택에 넣고 `}` 면 꺼내세요. 꺼낼 것이 없으면 그 줄이 답입니다. 끝까지 문제가 없었는데 스택이 남아 있으면 바닥(`stack[0]`)이 답입니다. `grep -c` 로 개수만 세면 어느 줄인지 알 수 없습니다.', 'python3 - <<''EOF'' > /tmp/unmatched.txt
stack = []
ans = None
for n, line in enumerate(open(''/root/algo/site.conf''), 1):
    for c in line.split(''#'')[0]:
        if c == ''{'':
            stack.append(n)
        elif c == ''}'':
            if not stack:
                ans = n
                break
            stack.pop()
    if ans:
        break
if ans is None and stack:
    ans = stack[0]
print(ans)
EOF
cat /tmp/unmatched.txt

# 스택에 ''여는 괄호 자체'' 대신 줄 번호를 넣으면 어디서 열었는지 바로 알 수 있다
# 닫는 줄이 빠진 경우 실제로 빠진 곳은 그 블록 끝이지만, 도구가 가리킬 수 있는 것은 닫히지 않은 여는 줄이다(nginx -t 도 파일 끝에서 오류를 낸다)', '["sh", "-c", "rm -f /root/algo/site.conf /tmp/unmatched.txt /var/tmp/.lab_brace && mkdir -p /root/algo && echo aW1wb3J0IHJhbmRvbQpyID0gcmFuZG9tLlJhbmRvbSgpCmxpbmVzID0gW10KbmFtZXMgPSBbJ3Vwc3RyZWFtJywgJ3NlcnZlcicsICdsb2NhdGlvbicsICdtYXAnLCAnbGltaXRfZXhjZXB0JywgJ2lmJ10KZGVmIGJsb2NrKGRlcHRoKToKICAgIG4gPSByLnJhbmRpbnQoMiwgNSkKICAgIGZvciBfIGluIHJhbmdlKG4pOgogICAgICAgIGluZCA9ICcgICAgJyAqIGRlcHRoCiAgICAgICAgayA9IHIucmFuZG9tKCkKICAgICAgICBpZiBkZXB0aCA8IDQgYW5kIGsgPCAwLjM1OgogICAgICAgICAgICBubSA9IHIuY2hvaWNlKG5hbWVzKQogICAgICAgICAgICBhcmcgPSByLmNob2ljZShbJy9hcGknLCAnL3N0YXRpYycsICdiYWNrZW5kJywgJyRob3N0JywgJygkcmVxdWVzdF9tZXRob2QgPSBQT1NUKScsICdHRVQnXSkKICAgICAgICAgICAgbGluZXMuYXBwZW5kKGYne2luZH17bm19IHthcmd9IHt7JykKICAgICAgICAgICAgYmxvY2soZGVwdGggKyAxKQogICAgICAgICAgICBsaW5lcy5hcHBlbmQoZid7aW5kfX19JykKICAgICAgICBlbGlmIGsgPCAwLjQ1OgogICAgICAgICAgICBsaW5lcy5hcHBlbmQoZid7aW5kfSMg7JiI7KCEIOyEpOyglTogbG9jYXRpb24gL29sZCB7eyByZXR1cm4gMzAxIC9uZXc7IH19JyBpZiByLnJhbmRvbSgpIDwgMC41IGVsc2UgZid7aW5kfSMgVE9ETyB9fSDsoJXrpqwnKQogICAgICAgIGVsc2U6CiAgICAgICAgICAgIGxpbmVzLmFwcGVuZChmJ3tpbmR9e3IuY2hvaWNlKFsicHJveHlfcGFzcyBodHRwOi8vYmFja2VuZDsiLCAicm9vdCAvdmFyL3d3dzsiLCAiYWRkX2hlYWRlciBYLUlkICRyZXF1ZXN0X2lkOyIsICJrZWVwYWxpdmUgMzI7IiwgInJldHVybiAyMDA7IiwgInRyeV9maWxlcyAkdXJpICR1cmkvID00MDQ7Il0pfScpCndoaWxlIGxlbihsaW5lcykgPCAyNTA6CiAgICBsaW5lcy5hcHBlbmQoJ2h0dHAgeycpCiAgICBibG9jaygxKQogICAgbGluZXMuYXBwZW5kKCd9JykKIyDtlZjrgpjrpbwg66ed6rCA65yo66aw64ukOiDri6vripQg7KSEIO2VmOuCmOulvCDsp4DsmrDqsbDrgpgo66q7IOuLq+2ejCDsl6zripQg7KSEKSwg64ur64qUIOykhCDtlZjrgpjrpbwg642UIOuEo+uKlOuLpCjrgqjripQg64ur64qUIOykhCkKb3BlbnMgPSBbaSBmb3IgaSwgbCBpbiBlbnVtZXJhdGUobGluZXMpIGlmIGwucnN0cmlwKCkuZW5kc3dpdGgoJ3snKSBhbmQgbm90IGwubHN0cmlwKCkuc3RhcnRzd2l0aCgnIycpXQppZiByLnJhbmRvbSgpIDwgMC41OgogICAgaSA9IHIuY2hvaWNlKG9wZW5zKQogICAgZCA9IDAKICAgIGZvciBqIGluIHJhbmdlKGksIGxlbihsaW5lcykpOgogICAgICAgIHMgPSBsaW5lc1tqXS5zcGxpdCgnIycpWzBdCiAgICAgICAgZCArPSBzLmNvdW50KCd7JykgLSBzLmNvdW50KCd9JykKICAgICAgICBpZiBkID09IDA6CiAgICAgICAgICAgIGJyZWFrCiAgICBkZWwgbGluZXNbal0KZWxzZToKICAgIGogPSByLnJhbmRpbnQoMTAsIGxlbihsaW5lcykgLSAxMCkKICAgIGluZCA9IGxpbmVzW2pdWzpsZW4obGluZXNbal0pIC0gbGVuKGxpbmVzW2pdLmxzdHJpcCgpKV0KICAgIGxpbmVzLmluc2VydChqLCBpbmQgKyAnfScpCm9wZW4oJy9yb290L2FsZ28vc2l0ZS5jb25mJywgJ3cnKS53cml0ZSgnXG4nLmpvaW4obGluZXMpICsgJ1xuJykKIyDquLDrjIDqsJLsnYAg66y47KCc7JeQIOyggeydgCDsoJXsnZgg6re464yA66GcIOqzhOyCsO2VnOuLpApzdCwgYW5zID0gW10sIE5vbmUKZm9yIG4sIGwgaW4gZW51bWVyYXRlKGxpbmVzLCAxKToKICAgIGZvciBjIGluIGwuc3BsaXQoJyMnKVswXToKICAgICAgICBpZiBjID09ICd7JzoKICAgICAgICAgICAgc3QuYXBwZW5kKG4pCiAgICAgICAgZWxpZiBjID09ICd9JzoKICAgICAgICAgICAgaWYgbm90IHN0OgogICAgICAgICAgICAgICAgYW5zID0gbgogICAgICAgICAgICAgICAgYnJlYWsKICAgICAgICAgICAgc3QucG9wKCkKICAgIGlmIGFuczoKICAgICAgICBicmVhawppZiBhbnMgaXMgTm9uZToKICAgIGFucyA9IHN0WzBdCm9wZW4oJy92YXIvdG1wLy5sYWJfYnJhY2UnLCAndycpLndyaXRlKGYne2Fuc31cbicpCg== | base64 -d > /var/tmp/.lab_gen.py && python3 /var/tmp/.lab_gen.py; rc=$?; rm -f /var/tmp/.lab_gen.py; exit $rc"]', '["sh", "-c", "( [ -s /var/tmp/.lab_brace ] && [ \\"$(sed \\"s/[ \\\\t]*$//\\" /tmp/unmatched.txt 2>/dev/null | grep .)\\" = \\"$(grep . /var/tmp/.lab_brace)\\" ] )"]', 'terminal', NULL, NULL, NULL, NULL, NULL, '[{"label": "어긋난 중괄호의 줄 번호가 맞다", "cmd": ["sh", "-c", "[ -s /var/tmp/.lab_brace ] && [ \\"$(sed \\"s/[ \\\\t]*$//\\" /tmp/unmatched.txt 2>/dev/null | grep .)\\" = \\"$(grep . /var/tmp/.lab_brace)\\" ]"]}]', '[{"title": "Python 문서: 리스트를 스택으로 쓰기", "url": "https://docs.python.org/3/tutorial/datastructures.html#using-lists-as-stacks"}, {"title": "Python 문서: queue", "url": "https://docs.python.org/3/library/queue.html"}]'
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1160 AND order_index = 9);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1160, 10, '호출 추적에서 가장 깊은 경로 찾기', '`/root/algo/trace.log` 는 함수 호출 추적입니다. 줄 모양은 `1234 enter fetch`, `1240 exit fetch` 이고, 들어가고 나오는 짝이 모두 맞습니다(같은 함수가 다른 곳에서 또 불릴 수 있음).

호출이 **가장 깊었던 순간의 경로**를 바깥부터 ` > ` 로 이어 `/tmp/deepest.txt` 에 적으세요. 예: `main > load > fetch > retry`. 가장 깊은 순간이 여럿이면 **처음 나온 것**입니다.', '`enter` 면 이름을 스택에 넣고 `exit` 면 꺼내세요. 넣은 직후 스택 길이가 지금까지의 최대보다 **크면** 그때의 스택을 복사해 둡니다(`list(stack)`). 복사하지 않고 스택을 그대로 담아 두면 나중에 꺼낼 때 함께 바뀝니다.', 'python3 - <<''EOF'' > /tmp/deepest.txt
stack, best = [], []
for line in open(''/root/algo/trace.log''):
    _, kind, name = line.split()
    if kind == ''enter'':
        stack.append(name)
        if len(stack) > len(best):
            best = list(stack)
    else:
        stack.pop()
print('' > ''.join(best))
EOF
cat /tmp/deepest.txt

# 스택의 지금 모습이 곧 호출 경로다. 디버거의 backtrace, 분산 추적의 부모-자식 span 도 같은 구조
# 같은 이름이 다시 불려도 스택에는 따로 쌓인다. 이름으로 찾아 지우면(remove) 엉뚱한 칸이 빠진다', '["sh", "-c", "rm -f /root/algo/trace.log /tmp/deepest.txt /var/tmp/.lab_deep && mkdir -p /root/algo && echo aW1wb3J0IHJhbmRvbQpyID0gcmFuZG9tLlJhbmRvbSgpCmZucyA9IFsncGFyc2UnLCAnbG9hZCcsICd2YWxpZGF0ZScsICdmZXRjaCcsICdyZXRyeScsICdkZWNvZGUnLCAncmVuZGVyJywgJ3NhdmUnLCAnbG9jaycsICdmbHVzaCcsICdjb21taXQnLCAnbm90aWZ5J10KbGluZXMgPSBbXQpiZXN0ID0gW10KZGVmIGNhbGwobmFtZSwgcGF0aCwgZGVwdGgpOgogICAgZ2xvYmFsIGJlc3QKICAgIHBhdGggPSBwYXRoICsgW25hbWVdCiAgICBsaW5lcy5hcHBlbmQoZid7bGVuKGxpbmVzKSAqIDMgKyAxMDAwfSBlbnRlciB7bmFtZX0nKQogICAgaWYgbGVuKHBhdGgpID4gbGVuKGJlc3QpOgogICAgICAgIGJlc3QgPSBwYXRoCiAgICBpZiBkZXB0aCA8IHIucmFuZGludCgzLCAxNCk6CiAgICAgICAgZm9yIF8gaW4gcmFuZ2Uoci5yYW5kaW50KDAsIDMpKToKICAgICAgICAgICAgY2FsbChyLmNob2ljZShmbnMpLCBwYXRoLCBkZXB0aCArIDEpCiAgICBsaW5lcy5hcHBlbmQoZid7bGVuKGxpbmVzKSAqIDMgKyAxMDAwfSBleGl0IHtuYW1lfScpCndoaWxlIGxlbihsaW5lcykgPCAzMDAwOgogICAgY2FsbCgnbWFpbicsIFtdLCAwKQpvcGVuKCcvcm9vdC9hbGdvL3RyYWNlLmxvZycsICd3Jykud3JpdGUoJ1xuJy5qb2luKGxpbmVzKSArICdcbicpCm9wZW4oJy92YXIvdG1wLy5sYWJfZGVlcCcsICd3Jykud3JpdGUoJyA+ICcuam9pbihiZXN0KSArICdcbicpCg== | base64 -d > /var/tmp/.lab_gen.py && python3 /var/tmp/.lab_gen.py; rc=$?; rm -f /var/tmp/.lab_gen.py; exit $rc"]', '["sh", "-c", "( [ -s /var/tmp/.lab_deep ] && [ \\"$(sed \\"s/[ \\\\t]*$//\\" /tmp/deepest.txt 2>/dev/null | grep .)\\" = \\"$(grep . /var/tmp/.lab_deep)\\" ] )"]', 'terminal', NULL, NULL, NULL, NULL, NULL, '[{"label": "가장 깊은 호출 경로가 맞다", "cmd": ["sh", "-c", "[ -s /var/tmp/.lab_deep ] && [ \\"$(sed \\"s/[ \\\\t]*$//\\" /tmp/deepest.txt 2>/dev/null | grep .)\\" = \\"$(grep . /var/tmp/.lab_deep)\\" ]"]}]', '[{"title": "Python 문서: 리스트를 스택으로 쓰기", "url": "https://docs.python.org/3/tutorial/datastructures.html#using-lists-as-stacks"}, {"title": "Python 문서: queue", "url": "https://docs.python.org/3/library/queue.html"}]'
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1160 AND order_index = 10);
