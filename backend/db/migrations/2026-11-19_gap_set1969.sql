-- 세트 1969. 여러 번 실행해도 안전하다 (NOT EXISTS 가드). 원본: scripts/content-gen 의 세트 정의(502~504 는 gen_pilot_sets.py, 그 밖은 new_sets/set1969.py). 새 설치는 02_content_snapshot.sql. docs/specs/spec_pilot_gap_sets.md
INSERT INTO quest_set (id, title, description, sandbox_type, category)
SELECT 1969, '저장소의 5년 뒤: 오래된 데이터 치우기, 한 달 값 셈하기, 멈추지 않고 저장소 옮기기', '저장소는 고른 날보다 **몇 년 뒤**에 더 어렵습니다. 데이터는 쌓이고, 값은 오르고, 언젠가는 옮겨야 합니다. 그날을 위해 지금 무엇을 정해 둘 수 있을까요?', 'quiz', '시스템 설계'
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest_set WHERE id = 1969);
UPDATE quest_set SET display_order = 0, unit_id = (SELECT id FROM unit WHERE id = 251), icon = '🏚️' WHERE id = 1969;
ALTER TABLE quest_set ADD COLUMN IF NOT EXISTS use_case VARCHAR(255) NULL;
UPDATE quest_set SET use_case = '데이터가 쌓여 느려지고 비싸진 서비스에서 무엇을 지우고, 옮기고, 남길지 순서 있게 정할 수 있어요.' WHERE id = 1969;

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1969, 1, '1년 뒤의 크기와 값', '활동 기록이 하루에 100GB 씩 쌓입니다. 복제본까지 세 벌을 두고, 빠른 디스크는 1TB 에 한 달 10만 원, 객체 저장소는 (안에서 알아서 여러 벌을 두므로 한 벌 값으로) 1TB 에 한 달 3만 원이라고 합시다. 1년치를 저장하는 한 달 값을 셈하세요.', '하루 100GB × 365 = 36.5TB 입니다. 빠른 디스크는 세 벌입니다.', NULL, NULL, '[]', 'fill', '["1,095만 원", "365만 원", "190만 원", "19만 원", "오래된 기록은 느리게 읽어도 된다는 것", "모든 기록을 1초 안에 읽어야 한다는 것"]', NULL, '36.5 × 3 = 109.5TB × 10만 원 = **1,095만 원**, 나누면 3 × 3 × 10만 = 90만 원에 33.5 × 3만 ≈ 100만 원을 더해 **약 190만 원**입니다. 여섯 배 가까운 차이는 기술이 아니라 "**석 달 전 기록을 찾는 데 1분이 걸려도 되나요?**" 라는 질문 하나에서 나옵니다.', '[0, 2, 4]', '빠른 디스크에 모두 두면 36.5 × 3 × 10만 = 한 달 약 {0}, 최근 30일(3TB)만 빠른 디스크에 두고 나머지 33.5TB 를 객체 저장소에 두면 90만 + 약 100만 = 약 {1} 이다. 그러려면 {2} 이 전제다.', NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1969 AND order_index = 1);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1969, 2, '1년 지난 줄 지우기', '기록 표에서 1년 지난 줄을 날마다 `DELETE` 로 2,000만 줄씩 지웁니다. 지우는 두 시간 동안 서비스가 느려지고, 지운 뒤에도 디스크는 거의 줄지 않습니다. 이 표를 처음부터 어떻게 만들었으면 좋았을까요?', '지울 때의 단위는 늘 "하루치" 입니다. 저장하는 단위도 그렇다면요?', NULL, NULL, '[]', 'choice', '["지운 표시 열을 두고 1년 지난 줄에 표시만 한다. 화면에서는 표시된 줄을 거르면 되니 지우는 작업 자체가 필요 없어진다", "1년치만 들어가는 크기의 디스크를 쓴다", "기록 시각에 색인을 더해 지울 줄을 빨리 찾게 한다", "날짜마다 구역(파티션)을 나눠 두고, 1년 지난 날의 구역을 통째로 떼어 버린다"]', 3, '줄을 하나씩 지우면 2,000만 번의 고치기이고, 색인과 되돌리기 기록까지 함께 바뀝니다. 구역을 떼는 것은 **파일 하나를 버리는 일**이라 금세 끝나고 디스크도 바로 돌아옵니다.

- 표시만 하면 디스크는 계속 늘고, 모든 질문이 지운 줄까지 건너뛰어야 합니다. 며칠 안에 되살릴 수 있어야 하는 데이터에는 알맞습니다.
- 색인이 있으면 찾기는 빨라지지만 지우는 일의 양은 그대로입니다. 없는데 표 전체를 훑고 있었다면 도움이 됩니다.

**언제 버릴지**는 저장하는 모양을 정하는 조건입니다. 첫날에 물어보세요.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1969 AND order_index = 2);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1969, 3, '지워 달라는 요청', '한 회원이 탈퇴하며 자기 데이터를 모두 지워 달라고 합니다. 회원 표에서는 바로 지웠습니다. 그런데 이 회원의 이메일은 분석용 저장소, 검색 색인, 5년 동안 보관하는 백업에도 있습니다. 설계에서 가장 빠뜨리기 쉬운 것은 무엇일까요?', '지난달의 백업으로 DB 를 되살리면 이 회원은 어떻게 되나요?', NULL, NULL, '[]', 'choice', '["회원 표의 지우기가 정말 되었는지 두 번 확인하는 것. 원본이 지워지면 나머지는 저절로 사라진다", "백업 파일을 모두 열어 이 회원의 줄을 하나하나 바로 지우는 것. 5년치라도 요청이 올 때마다 다시 만들면 된다", "사본이 어디에 있는지의 목록과, 백업을 되살렸을 때 지운 사람을 다시 지우는 절차", "탈퇴한 회원의 번호를 새 회원이 다시 쓰게 하는 것"]', 2, '데이터는 원본 하나가 아니라 **사본의 목록**으로 관리해야 합니다. 사본이 생길 때마다 "여기서는 언제, 어떻게 지워지나" 를 적습니다. 백업은 열어 고치기 어렵고 고치면 믿을 수 없게 되므로, 정해진 날에 통째로 사라지게 하고 되살릴 때 지울 사람의 목록을 다시 적용하는 방법을 흔히 씁니다. 백업을 얼마나 두어도 되는지는 법과 회사의 규칙을 확인하세요.

- 원본을 지워도 이미 복사된 것은 저절로 사라지지 않습니다.
- 요청마다 5년치 백업을 다시 만들면 그 과정에서 백업이 깨질 위험이 더 큽니다.
- 번호를 다시 쓰면 남은 기록이 다른 사람의 것이 되어 버립니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1969 AND order_index = 3);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1969, 4, '멈추지 않고 저장소 옮기기', '메시지 5억 건을 옛 저장소에서 새 저장소로 옮깁니다. 서비스는 멈출 수 없고, 문제가 생기면 언제든 옛 저장소로 돌아갈 수 있어야 합니다. 새로 오는 메시지를 빠뜨리지 않게 한 다음 지난 것을 채우고, 믿을 수 있는지 확인한 뒤에 읽기를 넘깁니다.', '지난 것을 먼저 복사하면, 복사하는 이틀 동안 새로 온 메시지는 어디에 있을까요?', NULL, NULL, '[]', 'order', '["읽기를 1%, 10%, 100% 로 조금씩 새 저장소로 옮긴다", "옛 저장소에 쓰기를 멈추고, 한동안 두었다가 없앤다", "새로 오는 메시지를 두 저장소에 함께 쓰기 시작한다", "같은 질문을 양쪽에 보내 답이 같은지 견준다", "지난 메시지를 새 저장소에 채운다. 이미 있으면 건너뛴다"]', NULL, '**함께 쓰기가 채우기보다 먼저**입니다. 거꾸로 하면 채우는 동안 온 메시지가 빠집니다. "이미 있으면 건너뛴다" 는 새로 쓴 것을 옛 값으로 덮지 않으려는 것입니다.

읽기를 모두 넘긴 뒤에도 옛 저장소에 한동안 계속 써 둡니다. 옛 저장소에 쓰기를 멈추는 순간 돌아갈 길이 사라지기 때문입니다.', '[2, 4, 3, 0, 1]', NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1969 AND order_index = 4);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1969, 5, '두 저장소의 답이 0.01% 다르다', '옮기는 중에 같은 질문을 양쪽에 보내 견주니 0.01% 가 다릅니다. 5억 건이면 5만 건입니다. 동료는 "이 정도면 넘겨도 된다" 고 합니다. 어떻게 할까요?', '다른 5만 건에 공통점이 있을까요? 있다면 넘긴 뒤에 어떤 사람에게 몰릴까요?', NULL, NULL, '[]', 'choice', '["다른 것을 몇십 건 뽑아 무엇이 비슷한지 본다. 까닭을 알기 전에는 넘기지 않는다", "넘긴다. 99.99% 가 같으면 사람이 알아차리지 못한다", "다른 것을 모두 옛 저장소의 값으로 덮어쓰고 그날 바로 넘긴다. 덮어쓴 뒤에는 양쪽이 같아지니 왜 달랐는지 찾을 필요는 없다", "두 저장소를 영원히 함께 쓰며 다를 때마다 옛것을 보여 준다"]', 0, '0.01% 가 고르게 흩어진 우연일 때는 드뭅니다. "이모지가 든 메시지", "수정한 메시지", "새벽 3시에 쓴 메시지" 처럼 **한 가지 버그**인 때가 많습니다. 까닭을 찾으면 고칠 것은 하나이고, 모르고 넘기면 어떤 사용자에게는 100% 가 틀립니다.

- 덮어써서 지금 같아져도, 어긋나게 만든 코드는 내일 또 어긋나게 만듭니다.
- 견주는 순간의 차이(한쪽에 아직 안 쓰인 것)도 섞여 있습니다. 몇 초 뒤에 다시 견줘 같아지는 것은 빼고 보세요.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1969 AND order_index = 5);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1969, 6, '가장 비싼 줄은 어디일까', '한 달 서버 값 1,000만 원의 내역입니다. 앱 서버 200만, DB 300만, 로그 저장과 검색 400만, 나머지 100만. 값을 줄이라는 말에 앱 서버를 작은 것으로 바꾸자는 의견이 나왔습니다. 무엇부터 볼까요?', '앱 서버 값을 반으로 줄이는 것과 로그를 반으로 줄이는 것은 저마다 얼마를 아끼나요? 로그는 무엇이 채우고 있을까요?', NULL, NULL, '[]', 'choice', '["앱 서버. 대수가 가장 많고 매일 쓰는 것이니 여기서 조금씩만 줄여도 모이면 가장 큰 돈이 되고 바꾸기도 쉽다", "DB. 데이터가 가장 중요하니 여기에 쓰는 돈부터 다시 본다", "모두 10% 씩 줄인다. 고르게 줄이는 편이 공평하다", "로그. 무엇이 양을 채우는지 세어 보고, 정상 요청의 자세한 로그를 일부만 남기고 보관 기간을 줄인다"]', 3, '가장 큰 덩어리이고, 줄여도 사용자가 겪는 것이 없는 덩어리입니다. 로그의 대부분은 보통 "정상 처리했습니다" 입니다. 오류는 모두 남기고 정상은 1% 만 남기면 **찾고 싶은 것은 그대로** 두고 양이 줄어듭니다.

- 앱 서버를 반으로 줄여도 100만 원이고, 붐빌 때 쓸 여유를 함께 잃습니다. 하루 종일 사용률이 5% 라면 볼 만합니다.
- DB 는 줄였다가 모자라면 되돌리기 어렵습니다.

값도 성능과 같습니다. **재 보고, 가장 큰 것부터** 봅니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1969 AND order_index = 6);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1969, 7, '되돌리기 쉬운 것과 어려운 것', '새 서비스를 시작하며 정할 것이 넷입니다. 이 가운데 나중에 바꾸기가 **가장 어려워서** 지금 시간을 가장 많이 들여야 할 것은 무엇일까요?', '2년 뒤 데이터가 10억 줄 쌓였고 바깥의 다른 회사들도 우리 번호를 저장해 두었다고 생각해 보세요.', NULL, NULL, '[]', 'choice', '["캐시를 어느 제품으로 할지, 서버마다 몇 GB 를 줄지", "앱 서버를 몇 대로 시작하고 어떤 크기의 서버를 고를지", "데이터를 무엇으로 나누고 가리킬지(나누는 열쇠와 번호의 모양)", "로그를 며칠 보관하고 어떤 화면에서 볼지"]', 2, '나누는 열쇠를 바꾸려면 **모든 데이터를 다시 옮겨야** 하고, 번호의 모양은 다른 회사의 DB 와 사용자가 저장한 링크에까지 퍼져 있습니다. 캐시, 서버 크기, 보관 기간은 설정을 바꾸고 하루 이틀이면 됩니다.

모든 결정을 똑같이 오래 고민할 수는 없습니다. 먼저 "**이것을 바꾸려면 무엇을 해야 하지?**" 를 물어, 되돌리기 쉬운 것은 빨리 정하고 어려운 것에 시간을 씁니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1969 AND order_index = 7);
