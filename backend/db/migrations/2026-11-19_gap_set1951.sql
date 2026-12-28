-- 세트 1951. 여러 번 실행해도 안전하다 (NOT EXISTS 가드). 원본: scripts/content-gen 의 세트 정의(502~504 는 gen_pilot_sets.py, 그 밖은 new_sets/set1951.py). 새 설치는 02_content_snapshot.sql. docs/specs/spec_pilot_gap_sets.md
INSERT INTO quest_set (id, title, description, sandbox_type, category)
SELECT 1951, '느려지는 까닭: 90% 에서 갑자기 길어지는 줄, 들쭉날쭉한 처리 시간, 한 구역이 빠질 때의 여유', 'CPU 90% 는 "아직 10% 남았다" 일까요, "이미 늦었다" 일까요? 줄이 길어지는 까닭을 숫자로 따져, 서버를 얼마나 비워 둬야 하는지 스스로 정해 봅니다.', 'quiz', '시스템 설계'
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest_set WHERE id = 1951);
UPDATE quest_set SET display_order = 0, unit_id = (SELECT id FROM unit WHERE id = 250), icon = '📐' WHERE id = 1951;
ALTER TABLE quest_set ADD COLUMN IF NOT EXISTS use_case VARCHAR(255) NULL;
UPDATE quest_set SET use_case = '"CPU 가 70% 인데 왜 벌써 늘려야 하나요?" 라는 물음에 줄이 길어지는 모양으로 답할 수 있어요.' WHERE id = 1951;

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1951, 1, '트래픽이 조금 늘었을 뿐인데', '일꾼 하나가 요청을 하나씩 처리합니다. 한 건 처리에 평균 10ms 가 걸리므로 최대는 100 TPS 입니다. 요청은 제멋대로 들쭉날쭉 들어오고, 이런 줄에서 응답 시간은 평균적으로 **처리 시간 ÷ (1 − 사용률)** 입니다.

80 TPS 이던 트래픽이 90 TPS 로 약 12% 늘었습니다. 평균 응답 시간은 어떻게 될까요?', '80 TPS 의 사용률은 80% 입니다. 1 − 0.8 로 나눠 보고, 90% 도 똑같이 해 보세요.', NULL, NULL, '[]', 'choice', '["50ms 에서 56ms 로, 트래픽처럼 약 12% 늘어난다", "10ms 그대로다. 아직 한계인 100 TPS 에 닿지 않았다", "50ms 에서 100ms 로, 두 배가 된다", "100ms 에서 1,000ms 로, 열 배가 된다"]', 2, '80% 일 때 10 ÷ 0.2 = **50ms**, 90% 일 때 10 ÷ 0.1 = **100ms** 입니다. 트래픽은 12% 늘었는데 응답은 두 배입니다. 95% 면 10 ÷ 0.05 = 200ms 로 또 두 배가 됩니다.

나누는 수가 "남은 여유" 이기 때문입니다. 여유가 20% 에서 10% 로 **반이 되면** 기다림은 두 배가 됩니다. 그래서 사용률은 "얼마나 찼나" 보다 "여유가 얼마나 남았나" 로 읽는 편이 낫습니다.

- 트래픽에 비례해 조금만 느려지는 것은 여유가 많을 때(20% → 25%)의 모습입니다.
- 10ms 그대로인 것은 요청이 줄을 서지 않게 정확히 10ms 간격으로 올 때뿐입니다.

실제 서버는 일꾼이 여럿이라 이 식보다 늦게 휘지만, 끝에서 갑자기 꺾이는 모양은 같습니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1951 AND order_index = 1);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1951, 2, '평균 처리 시간이 같은 두 서비스', '서비스 A 는 모든 요청이 딱 10ms 걸립니다. 서비스 B 는 99% 가 1ms, 1% 가 901ms 라서 **평균은 똑같이 10ms** 입니다. 둘 다 일꾼 하나가 70 TPS 를 받습니다(사용률 70%). 기다리는 시간은 어떻게 다를까요?', 'B 에서 901ms 짜리가 처리되는 동안 새 요청은 몇 건이나 도착할까요?', NULL, NULL, '[]', 'choice', '["평균 처리 시간과 사용률이 같으므로 기다리는 시간도 같다", "B 가 훨씬 길다. 긴 요청 하나 뒤에 수십 건이 줄을 선다", "B 가 짧다. 요청의 99% 가 1ms 만에 끝나 줄이 금방 빠진다", "A 가 길다. 모든 요청이 10ms 씩 일꾼을 붙잡고 있기 때문이다"]', 1, '901ms 동안 70 × 0.9 ≈ **63건**이 도착해 모두 뒤에 섭니다. 1ms 짜리 요청들이 남의 901ms 를 기다립니다. 처리 시간이 들쭉날쭉할수록, 평균과 사용률이 같아도 줄은 길어집니다.

그래서 "평균 10ms, 사용률 70%" 라는 말만으로는 응답이 빠른지 알 수 없습니다. 느린 요청을 고치면 그 요청뿐 아니라 **뒤에 서 있던 빠른 요청**도 함께 빨라집니다. 긴 일을 다른 일꾼에게 떼어 놓는 까닭도 같습니다.

- 줄이 금방 빠진다는 말은 긴 요청이 없는 동안에만 맞습니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1951 AND order_index = 2);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1951, 3, '창구마다 줄을 설까, 한 줄로 설까', '일꾼 네 개가 있습니다. 지금은 요청이 오면 무작위로 일꾼 하나를 정해 **그 일꾼의 줄**에 세웁니다. 모두 한 줄로 서서 먼저 빈 일꾼이 다음 요청을 가져가게 바꾸면 어떻게 될까요? 요청 수와 일꾼 수는 그대로입니다.', '지금 방식에서, 옆 일꾼이 놀고 있는데도 기다리는 요청이 생길 수 있나요?', NULL, NULL, '[]', 'choice', '["최대 처리량은 같지만 기다리는 시간이 크게 준다", "최대 처리량이 네 배가 되어 기다림이 사라진다", "사용률이 낮아져 일꾼을 줄여도 응답 시간이 같아진다", "달라지지 않는다. 일의 양과 일꾼 수가 그대로이기 때문이다"]', 0, '줄을 따로 세우면 한 일꾼 앞에는 다섯이 서 있고 옆 일꾼은 노는 순간이 생깁니다. 한 줄로 서면 **노는 일꾼이 있는데 기다리는 요청**이 없어집니다. 할 일의 양과 일꾼의 속도는 그대로라 최대 처리량과 사용률은 바뀌지 않습니다.

로드밸런서가 서버를 무작위나 차례대로 고르면 "창구마다 줄" 이 되고, 지금 처리 중인 요청이 적은 서버로 보내면(least connections) "한 줄" 에 가까워집니다. 큐에서 작업자가 스스로 꺼내 가는 구조는 처음부터 한 줄입니다.

- 따로 서는 줄에도 쓸모가 있습니다. 같은 손님의 일을 순서대로 처리해야 하거나, 한 고객이 줄 전체를 막지 못하게 할 때입니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1951 AND order_index = 3);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1951, 4, '세 구역 가운데 하나가 빠져도', '서버 12대를 세 구역에 4대씩 두었습니다. 한 구역이 통째로 빠져도 남은 서버의 CPU 가 **75% 를 넘지 않게** 하려고 합니다. 트래픽은 남은 서버로 고르게 옮겨 갑니다. 평소 CPU 는 최대 몇 % 까지 써도 될까요?', '구역 하나가 빠지면 12대가 하던 일을 8대가 합니다. 한 대의 일은 몇 배가 되나요?', NULL, NULL, '[]', 'choice', '["56%", "67%", "75%", "50%"]', 3, '8대가 12대의 일을 하면 한 대의 일은 12 ÷ 8 = **1.5배**입니다. 1.5배가 75% 이하여야 하므로 평소는 75 ÷ 1.5 = **50%** 입니다.

- 56% 는 네 구역일 때의 답입니다(75 × 3/4). 구역을 잘게 나눌수록 비워 둘 여유가 줄어듭니다.
- 67% 는 남은 서버를 100% 까지 써도 된다고 볼 때의 값입니다. 앞에서 본 것처럼 그 근처에서는 줄이 끝없이 길어집니다.

평소 50% 는 낭비처럼 보이지만 **장애가 난 날의 75%** 를 미리 사 둔 것입니다. "평소 CPU 가 낮으니 서버를 줄이자" 는 말이 나오면 이 계산부터 보여 주세요.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1951 AND order_index = 4);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1951, 5, '모두 처리했는데 모두 실패했다', '서버 한 대가 1초에 200건을 처리하고, 처리를 기다리는 줄은 2,000건까지 받습니다. 부르는 쪽은 **3초**를 기다린 뒤 포기합니다. 트래픽이 몰려 줄이 가득 찬 채 유지되는 동안 무슨 일이 벌어지고, 줄의 최대 길이는 얼마가 알맞을까요?', '줄 끝에 선 요청이 처리되기까지 몇 초가 걸리나요? 그때 부른 쪽은 아직 기다리고 있나요?', NULL, NULL, '[]', 'choice', '["200건은 성공하고 나머지만 실패하므로, 줄은 길수록 더 많이 살린다", "줄 끝의 요청만 늦으므로, 부르는 쪽이 10초를 기다리게 늘린다", "서버는 쉬지 않는데 성공이 거의 없다. 줄을 400건쯤으로 줄인다", "서버가 멈춘다. 줄을 아예 없애 몰리는 요청을 모두 바로 거절한다"]', 2, '줄 끝에 서면 2,000 ÷ 200 = **10초** 뒤에 처리됩니다. 부른 쪽은 3초에 떠났으니, 서버는 받을 사람이 없는 답을 1초에 200개씩 만듭니다. CPU 는 바쁜데 성공은 거의 0 입니다.

3초 안에 답하려면 기다림이 3초보다 짧아야 합니다. 여유를 두어 2초로 잡으면 200 × 2 = **400건**입니다. 401번째는 바로 거절합니다. 빨리 거절당한 쪽은 다른 방법을 쓸 수 있습니다.

- 10초를 기다리게 하면 숫자로는 맞지만, 화면 앞의 사람은 그 전에 새로 고침을 눌러 일을 두 배로 만듭니다. 사람이 기다리지 않는 뒷일이라면 쓸 수 있습니다.
- 줄을 아예 없애면 아주 잠깐 겹친 요청까지 거절합니다. 짧은 줄은 순간의 들쭉날쭉함을 받아 주는 완충입니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1951 AND order_index = 5);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1951, 6, 'p50 40ms, p99 1,200ms 에서 무엇부터 볼까', '검색 API 의 p50 은 40ms 로 늘 좋은데 p99 가 1,200ms 입니다. CPU 는 35% 이고 시간대에 따라 달라지지도 않습니다. 한 주 동안 p99 를 줄이라는 일을 맡았습니다. 가장 먼저 할 일은 무엇일까요?', '느린 1% 는 "운이 나쁜" 요청일까요, "다른 종류의" 요청일까요? 그것을 가르려면 무엇을 봐야 하나요?', NULL, NULL, '[]', 'choice', '["서버를 두 배로 늘려 요청이 기다리는 시간을 줄인다", "느린 1% 의 요청만 모아 검색어 길이, 결과 수, 고객별로 무엇이 다른지 본다", "모든 요청이 지나는 코드에서 가장 오래 걸리는 함수부터 빠르게 고친다", "검색 결과를 캐시해 평균 응답 시간을 줄이고 p99 가 따라 내려가는지 본다"]', 1, 'CPU 에 여유가 있고 시간대와 상관이 없으니 **줄을 서서** 느린 것은 아닌 듯합니다. 그러면 느린 1% 가 보통 요청과 **다른 일**을 하고 있을 가능성이 큽니다(결과가 10만 건인 검색어, 데이터가 유난히 많은 고객). 다른 점을 찾으면 고칠 곳이 정해집니다.

- 서버를 늘리는 것은 줄이 원인일 때(사용률이 높고 붐비는 시간에만 느림) 맞습니다.
- 모두가 지나는 코드를 빠르게 하면 p50 이 40 에서 35ms 가 됩니다. 1,160ms 가 숨은 곳은 거기가 아닙니다.
- 자주 오는 검색어는 이미 빠른 쪽일 때가 많습니다. 캐시는 평균을 줄이고 꼬리는 남기기 쉽습니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1951 AND order_index = 6);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1951, 7, '여유로 응답 시간을 셈하기', '일꾼 하나가 한 건을 20ms 에 처리하고 요청이 들쭉날쭉 들어옵니다. 사용률이 75% 일 때 평균 응답 시간을 구하려고 합니다. 빈칸을 채우세요.', '나누는 수는 찬 만큼이 아니라 **남은 만큼**입니다.', NULL, NULL, '[]', 'fill', '["0.75", "0.25", "1.75", "80ms", "27ms", "35ms"]', NULL, '남은 여유는 1 − 0.75 = **0.25** 이고, 20 ÷ 0.25 = **80ms** 입니다. 처리는 20ms 뿐이니 나머지 60ms 는 기다린 시간입니다.

0.75 로 나눈 27ms 는 반대로 찬 만큼을 쓴 값이고, 1.75 를 곱한 35ms 는 "75% 만큼 더 걸린다" 고 본 값입니다. 둘 다 80ms 에 한참 못 미칩니다. 줄은 생각보다 빨리 길어집니다.', '[1, 3]', '응답 시간 = 20ms ÷ {0} = {1}', NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1951 AND order_index = 7);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1951, 8, '느리다는 말을 들었을 때 좁혀 가는 순서', '"결제가 느려요" 라는 말을 들었습니다. 언제 어떤 요청이 느린지 정해져야 그 요청이 시간을 쓴 곳을 나눌 수 있고, 가장 큰 곳이 정해져야 그곳이 **일하느라** 느린지 **기다리느라** 느린지 물을 수 있습니다. 고칠 방법은 그 답에 따라 달라지고, 고친 뒤에는 처음에 잰 것과 같은 것을 다시 잽니다. 순서대로 놓으세요.', '앞 단계의 답이 있어야 다음 질문을 할 수 있습니다.', NULL, NULL, '[]', 'order', '["일하는 시간과 기다리는 시간을 나눈다", "느린 요청의 시각과 종류를 좁힌다", "처음과 같은 백분위로 다시 잰다", "요청 하나가 시간을 쓴 곳을 단계별로 나눈다", "일이면 코드나 쿼리를, 기다림이면 줄이나 여유를 고친다"]', NULL, '가운데의 "일이냐 기다림이냐" 가 갈림길입니다. 일하느라 느리면 서버를 늘려도 그 요청은 빨라지지 않습니다. 기다리느라 느리면 코드를 고쳐도 조금만 나아지고, 여유를 늘리거나 긴 일을 떼어 놓아야 합니다.

마지막에 다른 값으로 재면(처음은 p99, 나중은 평균) 좋아진 것처럼 보이기 쉽습니다.', '[1, 3, 0, 4, 2]', NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1951 AND order_index = 8);
