-- 세트 1334. 여러 번 실행해도 안전하다 (NOT EXISTS 가드). 원본: scripts/content-gen 의 세트 정의(502~504 는 gen_pilot_sets.py, 그 밖은 new_sets/set1334.py). 새 설치는 02_content_snapshot.sql. docs/specs/spec_pilot_gap_sets.md
INSERT INTO quest_set (id, title, description, sandbox_type, category)
SELECT 1334, '확률적 자료구조와 무작위: 조금 틀려도 아주 작고 빠르게', '정확함을 조금 내주고 메모리와 시간을 크게 줄이는 방법을 익힙니다. 블룸 필터, 카운트-민 스케치, 하이퍼로그로그, 스킵 리스트, 저수지 표집, 무작위 알고리즘의 두 종류를 퀴즈로 봅니다. 데이터베이스와 캐시, 모니터링 도구 안에 실제로 들어 있는 것들입니다.', 'linux', '알고리즘'
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest_set WHERE id = 1334);
UPDATE quest_set SET display_order = 218, unit_id = (SELECT id FROM unit WHERE id = 218), icon = '🎲' WHERE id = 1334;
ALTER TABLE quest_set ADD COLUMN IF NOT EXISTS use_case VARCHAR(255) NULL;
UPDATE quest_set SET use_case = '방문자 수 세기, 없는 데이터 걸러 내기처럼 규모가 큰 일을 메모리 몇 KB 로 처리하는 도구를 골라 쓰고, 어디가 틀릴 수 있는지도 말할 수 있어요.' WHERE id = 1334;

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1334, 1, '블룸 필터의 대답', '블룸 필터에 열쇠 100만 개를 넣고 어떤 열쇠가 있는지 물었습니다. 대답을 바르게 읽은 것은 무엇인가요?', '넣을 때 켠 칸은 다시 꺼지지 않습니다. 다른 열쇠들이 우연히 같은 칸을 모두 켜 두었을 수는 있습니다.', NULL, NULL, '[]', 'choice', '["\\"있다\\" 는 확실하고 \\"없다\\" 는 틀릴 수 있다", "\\"없다\\" 는 확실하고 \\"있다\\" 는 틀릴 수 있다", "둘 다 틀릴 수 있다", "둘 다 언제나 확실하다"]', 1, '넣은 열쇠라면 그 칸들이 반드시 켜져 있으니, 하나라도 꺼져 있으면 넣은 적이 없습니다. 반대는 아닙니다(거짓 양성). 열쇠마다 10비트쯤이면 거짓 양성이 약 1% 입니다. LSM 저장소는 파일마다 블룸 필터를 두어 **없는 열쇠를 찾으러 디스크를 읽는 일**을 막습니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1334 AND order_index = 1);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1334, 2, '블룸 필터에서 빼기', '기본 블룸 필터에서는 넣은 열쇠를 뺄 수 없습니다. 그 열쇠의 칸들을 끄면 어떤 일이 생길까요?', '한 칸을 여러 열쇠가 함께 켰을 수 있습니다.', NULL, NULL, '[]', 'choice', '["다른 열쇠가 \\"없다\\" 로 나올 수 있다", "거짓 양성의 비율이 오히려 더 늘어난다", "필터의 크기가 줄어든다", "해시 함수를 다시 골라야 한다"]', 0, '같은 칸을 쓰던 다른 열쇠까지 없는 것이 되어, 유일하게 확실하던 "없다" 마저 믿을 수 없게 됩니다. 빼기가 필요하면 칸마다 수를 세는 **카운팅 블룸 필터**나 지문을 담는 **쿠쿠 필터**를 쓰고, 아니면 주기적으로 새로 만듭니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1334 AND order_index = 2);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1334, 3, '저수지 표집', '끝이 언제일지 모르는 로그에서 k 줄을 **모두 같은 확률로** 뽑습니다. 지금까지 온 줄이 i 개(이번 줄 포함)일 때 빈칸을 채우세요.', '이번 줄이 뽑혀 있을 확률은 k/i 여야 합니다. `randrange(i)` 는 0 이상 i 미만의 수를 고르게 줍니다.', NULL, NULL, '[]', 'fill', '["i", "j < k", "k", "j == k", "len(stream)"]', NULL, 'i 번째 줄은 k/i 의 확률로 들어오고, 먼저 있던 줄은 알맞은 확률로 밀려나 끝까지 모두 k/n 으로 같아집니다. 메모리는 k 줄뿐입니다. `randrange(k)` 로 하면 새 줄이 언제나 들어와 최근 줄만 남습니다. 요청 추적에서 일부만 남길 때도 비슷한 생각을 씁니다.', '[0, 1]', 'for i, line in enumerate(stream, 1):
    if i <= k:
        box.append(line)
    else:
        j = random.randrange({0})
        if {1}:
            box[j] = line', NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1334 AND order_index = 3);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1334, 4, '방문자 수를 12KB 로', '하이퍼로그로그는 값을 해시한 뒤 **앞에서부터 이어진 0 의 최대 개수**를 봅니다. 칸을 하나만 쓴다고 할 때, 지금까지 본 해시 중 0 이 가장 길게 이어진 것이 10개라면 서로 다른 값은 대략 몇 개로 짐작할까요?', '동전을 던져 앞면이 연달아 10번 나오려면 보통 몇 번쯤 시도해야 할까요?', NULL, NULL, '[]', 'choice', '["10개 안팎", "100개 안팎", "1,000개 안팎", "100만 개 안팎"]', 2, '앞의 0 이 10개일 확률이 1/2¹⁰ 이라 대략 1,024개쯤 보았다고 짐작합니다. 하나로는 들쭉날쭉해서 칸을 수천 개로 나눠 평균을 냅니다. Redis 의 `PFCOUNT` 는 12KB 로 오차 0.81% 입니다. **같은 값이 여러 번 와도 해시가 같아** 답이 변하지 않고, 칸마다 큰 쪽을 고르면 두 서버의 것을 합칠 수도 있습니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1334 AND order_index = 4);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1334, 5, '카운트-민 스케치의 오차', '카운트-민 스케치는 줄이 여러 개인 표를 두고, 값마다 줄별 해시 칸에 1 을 더합니다. 횟수를 물으면 그 칸들의 **최솟값**을 답합니다. 이 답에 대해 맞는 것은 무엇인가요?', '칸에는 자기 것 말고 다른 값의 횟수가 섞여 들어갈 수만 있고, 빠질 수는 없습니다.', NULL, NULL, '[]', 'choice', '["실제 횟수보다 클 수 없다", "실제 횟수보다 작을 수 없다", "언제나 실제와 같다", "크거나 작을 확률이 반반이다"]', 1, '충돌은 더하기만 하므로 모든 칸이 실제 이상이고, 그중 가장 덜 섞인 최솟값이 실제에 가장 가깝습니다. 자주 나오는 값은 오차가 상대적으로 작아 **요청이 몰린 IP 나 인기 검색어** 찾기에 알맞습니다. 드물게 나온 값의 횟수는 크게 부풀 수 있습니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1334 AND order_index = 5);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1334, 6, '스킵 리스트', '스킵 리스트는 정렬된 연결 리스트 위에 급행 층을 쌓은 것입니다. 항목을 넣을 때 동전을 던져 앞면이면 한 층 더 올립니다. n 개일 때 찾기에 드는 **기대** 시간은 얼마인가요?', '한 층 올라갈 때마다 항목이 절반쯤으로 줄어듭니다.', NULL, NULL, '[]', 'choice', '["O(log n)", "O(1)", "O(√n)", "O(n log n)"]', 0, '층은 log₂ n 개쯤이고 층마다 몇 걸음이면 됩니다. 균형 트리처럼 회전하지 않아도 되어 짜기 쉽고, 순서대로 훑기도 편합니다. Redis 의 정렬 집합과 여러 LSM 저장소의 메모리 표가 씁니다. 운이 아주 나쁘면 O(n) 이지만 그럴 확률은 n 이 클수록 거의 0 입니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1334 AND order_index = 6);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1334, 7, '무엇이 무작위인가', '무작위 기준값을 쓰는 퀵 정렬과, 무작위 밑으로 소수를 판정하는 밀러-라빈 검사가 있습니다. 둘의 차이를 바르게 말한 것은 무엇인가요?', '퀵 정렬의 결과가 정렬이 안 되어 있을 수 있나요? 소수 판정은요?', NULL, NULL, '[]', 'choice', '["퀵 정렬은 답이, 밀러-라빈은 시간이 운에 달렸다", "둘 다 답이 틀릴 수 있다", "둘 다 답과 시간이 늘 같다", "퀵 정렬은 시간만, 밀러-라빈은 답이 운에 달렸다"]', 3, '답은 언제나 맞고 시간만 달라지는 것을 **라스베이거스**, 시간은 정해져 있고 답이 작은 확률로 틀리는 것을 **몬테카를로** 알고리즘이라고 합니다. 밀러-라빈은 한 번에 틀릴 확률이 1/4 이하라 20번 되풀이하면 1조 분의 1 아래입니다. 되풀이로 틀릴 확률을 마음대로 줄일 수 있다는 점이 힘입니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1334 AND order_index = 7);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1334, 8, '블룸 필터를 앞에 둔 조회', '저장소가 열쇠 하나를 찾을 때 블룸 필터를 먼저 봅니다. 필터를 통과했지만 실제로는 **없는** 열쇠였을 때 일어나는 일을 순서대로 놓으세요.', '필터는 칸 번호를 알아야 볼 수 있고, 디스크는 필터가 "있을지도" 라고 할 때만 읽습니다.', NULL, NULL, '[]', 'order', '["그 칸이 모두 켜져 있어 \\"있을지도 모른다\\" 고 본다", "파일에 없어 \\"없음\\" 을 돌려준다", "열쇠를 해시 여러 개로 칸 번호들로 바꾼다", "디스크의 파일에서 열쇠를 실제로 찾는다"]', NULL, '이것이 거짓 양성입니다. 답은 여전히 맞고, 디스크를 한 번 헛되이 읽었을 뿐입니다. 꺼진 칸이 하나라도 있으면 둘째 단계에서 바로 "없음" 으로 끝납니다. 이렇게 **틀려도 답이 아니라 시간만 손해**인 자리에 두는 것이 확률적 자료구조를 안전하게 쓰는 방법입니다.', '[2, 0, 3, 1]', NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1334 AND order_index = 8);
