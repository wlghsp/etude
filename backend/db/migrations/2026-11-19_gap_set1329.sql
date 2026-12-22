-- 세트 1329. 여러 번 실행해도 안전하다 (NOT EXISTS 가드). 원본: scripts/content-gen 의 세트 정의(502~504 는 gen_pilot_sets.py, 그 밖은 new_sets/set1329.py). 새 설치는 02_content_snapshot.sql. docs/specs/spec_pilot_gap_sets.md
INSERT INTO quest_set (id, title, description, sandbox_type, category)
SELECT 1329, '문자열 검색: KMP, Z, 라빈-카프, 매내처, 아호-코라식, 접미사 배열', '긴 글에서 패턴을 찾는 방법들을 원리부터 익힙니다. 단순 검색이 느려지는 때, 실패 함수로 되돌아가지 않는 KMP, 되풀이되는 단위 찾기, 구르는 해시와 충돌, 회문을 한 번에 구하는 매내처, 키워드 수만 개를 한 번에 찾는 아호-코라식, 접미사 배열을 퀴즈로 봅니다.', 'linux', '알고리즘'
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest_set WHERE id = 1329);
UPDATE quest_set SET display_order = 213, unit_id = (SELECT id FROM unit WHERE id = 213), icon = '🔎' WHERE id = 1329;
ALTER TABLE quest_set ADD COLUMN IF NOT EXISTS use_case VARCHAR(255) NULL;
UPDATE quest_set SET use_case = '로그에서 금지어 수만 개를 한 번에 찾거나, 되풀이되는 구간을 찾아내는 도구가 어떻게 도는지 알고 고를 수 있어요.' WHERE id = 1329;

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1329, 1, '단순 검색이 느려지는 글', '글의 모든 자리에서 패턴을 처음부터 맞춰 보는 단순 검색은 최악의 경우 O(글 × 패턴) 입니다. 다음 중 그 최악에 **가장 가까운** 경우는 무엇인가요?', '자리마다 패턴의 끝 가까이까지 맞다가 틀리는 경우를 찾으세요.', NULL, NULL, '[]', 'choice', '["글 aaaa…a 에서 패턴 aaa…ab", "글 abcd…z 에서 패턴 xyz", "영어 글에서 패턴 kubernetes", "글 aaaa…a 에서 패턴 baaa…a"]', 0, '자리마다 끝 글자에서야 틀려 패턴 길이만큼 비교합니다. `baaa…a` 는 첫 글자에서 바로 틀리니 빠르고, 보통 글도 첫 한두 글자에서 틀려 거의 O(글) 입니다. 그래서 평소에는 단순한 방법도 충분하지만, 0 과 1 만 있는 데이터나 일부러 만든 입력에서는 느려집니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1329 AND order_index = 1);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1329, 2, 'KMP 의 실패 함수', 'KMP 는 패턴의 각 자리까지에서 **앞부분이면서 동시에 뒷부분인 가장 긴 길이**(자기 자신 전체는 제외)를 미리 구해 둡니다. 패턴 `ababaca` 에서 `ababa` 까지의 값은 얼마인가요?', '`ababa` 의 앞에서 k 글자와 뒤에서 k 글자가 같은 가장 큰 k(5보다 작음)를 찾으세요.', NULL, NULL, '[]', 'choice', '["1", "2", "4", "3"]', 3, '앞 3글자 `aba` 와 뒤 3글자 `aba` 가 같습니다. 4글자는 `abab` 과 `baba` 로 다릅니다. `ababa` 까지 맞고 다음에서 틀리면, 이미 맞은 뒤 3글자가 패턴의 앞 3글자와 같다는 것을 아니 **글을 되돌아가지 않고** 패턴의 4번째 글자부터 이어 비교합니다. 그래서 O(글 + 패턴) 입니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1329 AND order_index = 2);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1329, 3, '되풀이되는 단위', '길이 n 인 기록 전체의 실패 함수 마지막 값이 k 입니다. `n - k` 가 n 을 **나누어떨어지게** 하면 기록은 앞 `n - k` 글자가 되풀이된 것입니다. `abcabcabc` 의 되풀이 단위 길이는 얼마인가요?', '앞부분이면서 뒷부분인 가장 긴 것은 `abcabc` 입니다.', NULL, NULL, '[]', 'choice', '["6", "9", "3", "1"]', 2, 'n = 9, k = 6 이라 9 − 6 = 3 이고 9 를 나누니 `abc` 가 세 번입니다. `abcab` 처럼 n = 5, k = 2 면 5 − 2 = 3 이 5 를 나누지 못해 온전히 되풀이된 것이 아닙니다. 주기적으로 찍히는 로그의 한 묶음을 찾을 때 쓸 수 있습니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1329 AND order_index = 3);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1329, 4, '구르는 해시', '라빈-카프는 길이 m 창의 해시를 한 칸 밀 때 처음부터 다시 구하지 않습니다. 창을 B 진법 수로 볼 때 빈칸을 채우세요. `P` 는 B 의 m−1 제곱을 M 으로 나눈 나머지입니다.', '나가는 글자는 가장 높은 자리입니다. 빼고 나서 한 자리 올린 뒤 새 글자를 맨 아래에 더합니다.', NULL, NULL, '[]', 'fill', '["out_char", "in_char", "B", "m", "h"]', NULL, '창을 미는 데 O(1) 이라 전체가 O(글) 입니다. 해시가 같아도 글자가 다를 수 있으니(**충돌**) 같으면 글자를 직접 비교하거나, 큰 소수 M 과 임의로 고른 B 를 써서 충돌 가능성을 아주 작게 합니다. M 이 작으면 값이 M 가지뿐이라 창이 많을 때 우연히 겹치는 일이 흔해집니다. rsync 가 바뀐 블록을 찾을 때 비슷한 구르는 검사합을 씁니다.', '[0, 1]', 'h = (h - {0} * P) % M
h = (h * B + {1}) % M', NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1329 AND order_index = 4);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1329, 5, '앞뒤가 같은 구간', '글에서 앞뒤로 읽어도 같은 가장 긴 구간(회문)을 찾습니다. 자리마다 양쪽으로 넓혀 보는 방법은 최악에 O(n²) 입니다. **매내처** 알고리즘이 O(n) 으로 줄이는 핵심은 무엇인가요?', '큰 회문 안에서는 가운데를 기준으로 왼쪽과 오른쪽이 거울처럼 같습니다.', NULL, NULL, '[]', 'choice', '["이미 찾은 회문 안의 거울 자리 값을 다시 쓴다", "글을 반으로 나눠 양쪽에서 따로 찾아 합친다", "글을 뒤집어 놓고 같은 글자가 있는 자리만 센다", "짝수 길이 회문은 없다고 보고 건너뛴다"]', 0, '지금까지 가장 오른쪽까지 닿은 회문 안의 자리라면, 거울 자리의 반지름을 그대로 가져와 **그 이상만** 넓혀 봅니다. 오른쪽 끝은 앞으로만 가니 전체 O(n) 입니다. 짝수 길이도 다루려면 글자 사이에 구분 글자를 끼워 모두 홀수 길이로 만듭니다. 뒤집은 글과의 최장 공통 구간은 회문이 아닌 답을 낼 수 있습니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1329 AND order_index = 5);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1329, 6, '금지어 3만 개를 한 번에', '100MB 로그에서 금지어 **3만 개**가 나온 횟수를 모두 셉니다. 금지어마다 로그를 처음부터 다시 읽지 않으려면 무엇을 써야 할까요?', '금지어들의 앞부분을 함께 쓰는 나무에, KMP 처럼 틀렸을 때 갈 곳을 더합니다.', NULL, NULL, '[]', 'choice', '["금지어마다 KMP", "매내처", "금지어를 정렬한 뒤 이진 탐색", "아호-코라식"]', 3, '금지어를 트라이에 넣고, 노드마다 "지금까지 맞은 글의 뒷부분이면서 나무에 있는 가장 긴 것" 으로 가는 **실패 링크**를 답니다. 글을 한 번만 읽으며 모든 금지어를 찾아 O(글 + 금지어 길이 합 + 찾은 수) 입니다. KMP 를 3만 번 돌리면 로그를 3만 번 읽습니다. `grep -F -f 목록파일` 과 침입 탐지 도구가 이런 방식을 씁니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1329 AND order_index = 6);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1329, 7, '접미사 배열', '글의 모든 뒷부분(접미사)을 사전순으로 정렬해 시작 자리만 적은 것이 **접미사 배열**입니다. 글이 고정돼 있고 패턴이 계속 바뀔 때 이것으로 패턴을 찾는 방법은 무엇인가요?', '패턴이 글 어딘가에 있다면, 어떤 접미사의 앞부분입니다.', NULL, NULL, '[]', 'choice', '["배열을 앞에서부터 훑으며 패턴과 같은 접미사를 찾는다", "패턴의 접미사 배열을 따로 만들어 둘을 합친다", "패턴으로 시작하는 접미사 구간을 이진 탐색한다", "배열에서 패턴 길이만큼 떨어진 자리끼리 비교한다"]', 2, '정렬돼 있으니 패턴으로 시작하는 접미사들이 한데 모여 있어, 양 끝을 이진 탐색하면 나온 횟수와 자리를 모두 압니다. 찾기는 O(패턴 × log 글) 로 글 길이와 거의 상관이 없습니다. 이웃한 접미사끼리 겹치는 앞부분 길이(LCP) 중 가장 큰 값이 **가장 긴 되풀이 구간**의 길이입니다. 글을 한 번 색인해 두고 여러 번 찾는 검색에 알맞습니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1329 AND order_index = 7);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1329, 8, 'KMP 로 한 글자 읽을 때', '패턴의 앞 `k` 글자까지 맞은 상태에서 글의 다음 글자 하나를 읽습니다. 처리 순서대로 놓으세요.', '틀리면 글은 그대로 두고 패턴 쪽만 줄입니다. 맞은 다음에야 끝까지 왔는지 볼 수 있습니다.', NULL, NULL, '[]', 'order', '["k 가 0 보다 크고 패턴의 다음 글자와 다르면, 실패 함수로 k 를 줄이기를 되풀이한다", "글에서 다음 글자 하나를 읽는다", "k 가 패턴 길이와 같으면 찾은 자리로 적고, 실패 함수로 k 를 줄여 겹친 것도 찾는다", "패턴의 다음 글자와 같으면 k 를 1 늘린다"]', NULL, 'k 는 글자마다 많아야 1 늘고, 줄어드는 횟수의 합은 늘어난 횟수를 넘지 못해 전체 O(글) 입니다. 찾은 뒤 k 를 0 으로 두면 `aaaa` 에서 `aa` 를 찾을 때 겹친 자리를 놓칩니다. 글을 되돌아가 읽지 않으므로 한 번 흘러가면 끝인 스트림에도 쓸 수 있습니다.', '[1, 0, 3, 2]', NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1329 AND order_index = 8);
