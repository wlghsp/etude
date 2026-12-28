-- 세트 1975. 여러 번 실행해도 안전하다 (NOT EXISTS 가드). 원본: scripts/content-gen 의 세트 정의(502~504 는 gen_pilot_sets.py, 그 밖은 new_sets/set1975.py). 새 설치는 02_content_snapshot.sql. docs/specs/spec_pilot_gap_sets.md
INSERT INTO quest_set (id, title, description, sandbox_type, category)
SELECT 1975, '언제 닫고 얼마나 기억할까: 창의 모양, 늦은 기록의 마감, 상태의 크기, 다시 세기', '끝나지 않는 흐름을 세려면 어딘가에서 **잘라야** 합니다. 어디서 자를까요? 늦은 기록을 얼마나 기다릴까요? 기다리는 동안 무엇을 메모리에 들고 있어야 할까요?', 'quiz', '시스템 설계'
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest_set WHERE id = 1975);
UPDATE quest_set SET display_order = 0, unit_id = (SELECT id FROM unit WHERE id = 254), icon = '⏳' WHERE id = 1975;
ALTER TABLE quest_set ADD COLUMN IF NOT EXISTS use_case VARCHAR(255) NULL;
UPDATE quest_set SET use_case = '실시간 집계를 부탁받았을 때 "얼마나 늦은 것까지 세나요?" 를 먼저 묻고 필요한 메모리까지 어림할 수 있어요.' WHERE id = 1975;

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1975, 1, '10분에 5번을 잡는 창', '"10분 안에 로그인을 5번 틀리면 잠근다" 는 규칙을 만듭니다. 시각을 00~10분, 10~20분처럼 **딱 잘라** 세었더니, 9분에 4번, 11분에 4번 틀린 사람이 잡히지 않았습니다. 어떻게 바꿔야 할까요?', '9분부터 11분 사이 2분 동안 몇 번 틀렸나요? 왜 두 토막으로 나뉘었나요?', NULL, NULL, '[]', 'choice', '["자르는 간격을 5분으로 줄인다. 더 잘게 자르면 경계에 걸친 것도 놓치지 않게 되고 메모리도 절반만 쓴다", "기준을 5번에서 4번으로 낮춘다. 그러면 두 토막 모두에서 잡힌다", "틀릴 때마다 \\"지금부터 거꾸로 10분\\" 을 센다. 사람마다 최근 틀린 시각 몇 개만 기억하면 된다", "하루에 틀린 수를 모두 센다. 경계가 하루에 한 번뿐이라 놓칠 일이 거의 없다"]', 2, '딱 자른 창은 **경계에 걸친 일**을 반으로 나눕니다. 이 규칙은 "어느 10분이든" 을 말하므로, 틀린 순간마다 거꾸로 10분을 봐야 합니다. 사람마다 최근 5번의 시각만 있으면 되니 메모리도 적습니다.

- 더 잘게 자르면 경계가 두 배로 늘어 더 많이 나뉩니다.
- 4번으로 낮추면 9분에 3번, 11분에 3번인 사람을 또 놓치고, 규칙에 없는 사람을 잠급니다.
- 시간당 매출처럼 겹치지 않게 모두 더해야 하는 수에는 딱 자른 창이 맞습니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1975 AND order_index = 1);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1975, 2, '얼마나 기다렸다 닫을까', '9시대(9:00~9:59)의 주문 수를 세어 재고 담당자에게 보냅니다. 담당자는 이 수를 보고 **10시 15분에 트럭을 보냅니다**. 도착하는 늦음을 재 보니 99% 는 5분 안, 99.9% 는 40분 안, 나머지는 몇 시간 뒤입니다. 9시의 수를 언제 닫을까요?', '늦게 닫을수록 맞지만, 10시 15분이 지난 뒤의 맞는 수는 누구에게 쓸모가 있나요?', NULL, NULL, '[]', 'choice', '["10시 정각에 닫는다. 9시가 끝났으니 더 기다릴 까닭이 없다", "10시 5분에서 10분 사이에 닫는다. 그 뒤에 온 것은 다음 날 정산에 더한다", "10시 40분까지 기다린다. 99.9% 가 모여야 믿을 만한 수라고 할 수 있고, 트럭은 조금 늦게 떠나면 된다", "모든 기록이 도착할 때까지 닫지 않는다"]', 1, '마감은 정확함과 빠르기를 바꾸는 자리이고, 답은 **그 수를 쓰는 사람의 시각**이 정합니다. 10시 5분이면 99% 가 들어와 있고 트럭 시각에도 맞습니다. 나머지 1% 는 버리지 않고 하루 정산에서 바로잡습니다.

- 정각에 닫으면 9시 59분에 일어나 10시 1분에 온 것까지 놓칩니다.
- 40분을 기다린 수는 0.9% 더 맞지만 트럭이 떠난 뒤에 옵니다. 청구서를 만드는 일이라면 이쪽이거나 더 늦게입니다.
- 모두 도착했다는 것은 알 방법이 없습니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1975 AND order_index = 2);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1975, 3, '들고 있어야 하는 상태의 크기', '사용자마다 1시간 동안의 활동을 셉니다. 1시간에 활동하는 사람은 200만 명이고 한 사람의 상태는 200바이트입니다. 늦은 기록을 받으려고 창을 닫지 않고 **2시간을 더** 기다리기로 했습니다.', '지금 창 하나와, 아직 닫지 않은 앞의 창 둘을 함께 들고 있어야 합니다.', NULL, NULL, '[]', 'fill', '["400MB", "4GB", "3개", "2개", "1.2GB", "800MB"]', NULL, '2,000,000 × 200 = 400,000,000바이트 = **400MB**, 창 **3개**면 **1.2GB** 입니다. "넉넉하게 하루를 기다리자" 고 하면 25개, 10GB 가 됩니다. 기다림은 시간만이 아니라 **메모리**로도 값을 치릅니다. 그래서 짧게 기다리고, 아주 늦은 것은 저장해 둔 원본으로 따로 바로잡습니다.', '[0, 2, 4]', '창 하나는 200만 × 200바이트 = {0}, 함께 열린 창은 {1}이므로 메모리는 약 {2} 가 필요하다.', NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1975 AND order_index = 3);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1975, 4, '죽었다 살아난 집계 서버', '집계 서버는 큐에서 읽어 메모리에서 셉니다. 1분마다 **센 수**를 DB 에 저장하고, 그와 따로 **어디까지 읽었는지**를 큐에 알립니다. 두 저장의 순서는 정해져 있지 않습니다. 서버가 가끔 죽었다 살아나면 수가 조금씩 많거나 적습니다. 왜일까요?', '센 수를 저장한 직후, 읽은 위치를 알리기 직전에 죽으면 다시 켜졌을 때 어디부터 읽을까요?', NULL, NULL, '[]', 'choice', '["1분이 너무 길다. 저장을 1초마다 하면 죽어도 거의 잃지 않으므로 센 수가 많아지거나 적어지는 일이 생기지 않는다", "큐가 메시지를 잃어버린다. 큐의 복제본을 늘린다", "메모리에서 세는 것이 문제다. 메시지마다 DB 의 수를 1 올린다", "두 저장이 따로라 그 사이에 죽으면 어긋난다. 센 수와 읽은 위치를 한 번에 함께 저장하고, 켜질 때 둘을 함께 읽는다"]', 3, '수만 저장되고 위치는 옛것이면 같은 것을 **다시 세어** 많아집니다. 위치만 저장되고 수가 옛것이면 그만큼 **빠집니다**. 둘을 같은 트랜잭션에 넣으면 언제 죽어도 "이 수는 여기까지 읽은 수" 가 맞습니다.

- 1초마다 저장해도 틈이 작아질 뿐 어긋남은 남습니다.
- 메시지마다 1을 올려도, 올린 직후 죽으면 같은 메시지를 다시 받아 또 올립니다. 이때도 메시지 번호를 함께 저장해야 합니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1975 AND order_index = 4);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1975, 5, '시계가 멈춘 창', '창은 "모든 갈래에서 10시 5분의 기록까지 봤다" 는 것이 확인되면 닫힙니다. 센서 20개 가운데 하나가 고장 나 **아무것도 보내지 않자**, 모든 창이 닫히지 않고 대시보드가 멈췄습니다. 어떻게 할까요?', '보내지 않는 센서와, 늦게 보내는 센서를 구별할 수 있나요?', NULL, NULL, '[]', 'choice', '["고장 난 센서를 찾아 고칠 때까지 기다린다. 하나라도 빠진 수를 보여 주면 틀린 정보를 주는 것이므로 멈춰 있는 편이 낫다", "모든 센서의 기록을 한 줄로 합쳐 받은 순서대로 센다", "한동안 아무것도 보내지 않는 갈래는 빼고 시각을 나아가게 한다. 뺀 갈래가 있다는 것은 화면에 표시한다", "창을 닫는 조건을 없애고 도착한 시각으로 센다"]', 2, '가장 느린 갈래가 전체의 시각을 붙잡는 것은 바르게 세기 위한 장치입니다. 하지만 **조용한 갈래**와 느린 갈래는 다릅니다. 몇 분 동안 아무 말이 없으면 쉬는 것으로 치고 나머지로 나아갑니다. 되살아나면 늦은 기록으로 다룹니다.

- 센서 하나 때문에 19개의 정보까지 못 보게 됩니다.
- 도착한 시각으로 세면 멈추지는 않지만 늦은 기록이 엉뚱한 시각에 들어갑니다.

기다리는 조건을 만들 때는 늘 "**영영 오지 않으면?**" 을 함께 적으세요.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1975 AND order_index = 5);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1975, 6, '어림해도 되는 수', '실시간 화면에 "지금까지 다녀간 사람 약 3,214만 명" 을 보여 줍니다. 정확히 세려고 사용자 번호를 모두 메모리에 두니 이 수 하나에만 수백 MB 이고, 페이지 5만 개마다 따로 세려면 수십 GB 가 듭니다. 1% 쯤 틀려도 된다고 합니다. 무엇이 알맞을까요?', '페이지마다의 수를 나중에 합쳐 "오늘 전체" 도 보여 줘야 합니다.', NULL, NULL, '[]', 'choice', '["사용자 100명 가운데 1명만 골라 정확히 세고 100을 곱한다. 어느 페이지에서나 오차가 똑같이 1% 안으로 들어온다", "페이지마다 고정된 작은 크기로 어림해 세는 요약(HyperLogLog)을 두고, 필요하면 요약끼리 합친다", "사용자 번호를 모두 디스크에 적고 볼 때마다 다시 센다", "페이지마다 방문 횟수를 세고 평균 방문 횟수로 나눈다"]', 1, '요약 하나는 몇 KB 에서 12KB 이고 사람이 수천만 명이어도 커지지 않습니다. 5만 개면 많아야 600MB 입니다. 무엇보다 요약끼리 **합칠 수 있어** 두 페이지를 모두 본 사람을 한 번만 셉니다.

- 100명 가운데 1명을 고르는 방법은 큰 페이지에서는 쓸 만하지만, 300명이 본 페이지에서는 뽑힌 사람이 3명쯤이라, 한두 명만 달라도 100명, 200명씩 틀어집니다.
- 볼 때마다 다시 세면 화면을 열 때마다 수천만 줄을 읽습니다.
- 방문 횟수를 평균으로 나누면 평균이 조금만 바뀌어도 함께 틀어집니다.

돈을 청구하는 수라면 어림하지 않습니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1975 AND order_index = 6);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1975, 7, '실시간 집계를 고쳐서 다시 세기', '세는 규칙에 버그가 있어 지난 3일의 수를 다시 세야 합니다. 원본 기록은 큐에 7일 동안 남아 있습니다. 화면은 다시 세는 동안에도 멈추지 않아야 하고, 문제가 있으면 옛 수로 돌아갈 수 있어야 합니다. 두 결과는 새 결과가 다 따라온 다음에 견줍니다.', '옛 결과를 고쳐 쓰지 말고 옆에 새로 만듭니다. 화면이 보는 곳은 마지막에 바꿉니다.', NULL, NULL, '[]', 'order', '["새 결과가 지금 시각까지 따라오기를 기다린다", "화면이 읽는 표를 새 표로 바꾼다", "고친 프로그램을 새 이름으로 띄워 3일 전부터 읽어 새 표에 쓰게 한다", "며칠 지켜본 뒤 옛 프로그램과 옛 표를 치운다", "버그와 상관없는 시간대의 수가 두 표에서 같은지 견준다"]', NULL, '원본을 남겨 두었기 때문에 가능한 일입니다. 큐의 보관 기간이 하루였다면 3일 전은 다시 셀 수 없습니다. 그래서 보관 기간은 "**버그를 알아채는 데 며칠이 걸리나**" 로도 정합니다.

다시 셀 때 알림이나 결제처럼 바깥으로 나가는 일이 함께 일어나지 않게 꺼 두는 것도 잊지 마세요.', '[2, 0, 4, 1, 3]', NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1975 AND order_index = 7);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1975, 8, '정말 실시간이어야 할까', '사장이 보는 매출 화면을 "실시간" 으로 만들어 달라고 합니다. 지금은 밤에 하루치를 셉니다. 흐름 처리 시스템을 새로 들이면 석 달이 걸립니다. 무엇부터 할까요?', '사장은 이 화면을 하루에 몇 번 보고, 보고 나서 무엇을 하나요?', NULL, NULL, '[]', 'choice', '["석 달을 들여 흐름 처리 시스템을 만든다. 실시간이라는 말은 초 단위를 뜻하고, 한번 만들어 두면 다른 팀도 언젠가 쓰게 된다", "새 기술은 위험하니 지금의 하루 한 번을 지키자고 설득한다", "화면이 열릴 때마다 주문 DB 에서 오늘 치를 모두 더한다", "10분마다 도는 작은 묶음 작업으로 바꿔 보여 주고, 더 빨라야 하는 결정이 있는지 묻는다"]', 3, '밤에 도는 작업을 "마지막으로 센 뒤의 것만" 세도록 바꾸면 10분마다 돌릴 수 있고 며칠이면 됩니다. 많은 "실시간" 은 10분이면 충분합니다. 10분으로 안 되는 **결정**(이상한 결제를 바로 막기)이 나오면 그때 흐름 처리를 들일 까닭이 생깁니다.

- 화면마다 주문 DB 를 훑으면 주문이 많은 날에 주문까지 느려집니다. 하루 주문이 수천 건이라면 가장 단순하고 좋은 방법입니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1975 AND order_index = 8);
