-- 세트 1978. 여러 번 실행해도 안전하다 (NOT EXISTS 가드). 원본: scripts/content-gen 의 세트 정의(502~504 는 gen_pilot_sets.py, 그 밖은 new_sets/set1978.py). 새 설치는 02_content_snapshot.sql. docs/specs/spec_pilot_gap_sets.md
INSERT INTO quest_set (id, title, description, sandbox_type, category)
SELECT 1978, '지역 하나가 통째로 사라진다면: 대기 방식 고르기, 바다를 건너는 시간, 남은 쪽의 용량', '서버 한 대, 건물 하나가 아니라 **지역 전체**가 멈추는 날을 설계합니다. 완벽하게 대비하면 값이 두 배가 넘습니다. 어디까지 대비할지를 숫자로 고릅니다.', 'quiz', '시스템 설계'
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest_set WHERE id = 1978);
UPDATE quest_set SET display_order = 0, unit_id = (SELECT id FROM unit WHERE id = 253), icon = '🌏' WHERE id = 1978;
ALTER TABLE quest_set ADD COLUMN IF NOT EXISTS use_case VARCHAR(255) NULL;
UPDATE quest_set SET use_case = '"다른 지역에도 두어야 하지 않나요?" 라는 말에 무엇을 얼마에 사는 것인지 견줘 답할 수 있어요.' WHERE id = 1978;

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1978, 1, '어디까지 대비할까', '사내 휴가 신청 시스템과 카드 결제 승인 시스템이 있습니다. 휴가 신청은 하루 멈춰도 종이로 할 수 있습니다. 결제 승인은 1분에 2,000만 원의 매출이 지나고, 5분 넘게 멈추면 계약을 어깁니다. 지역 장애에 대비하는 방식을 저마다 어떻게 고를까요?', '멈춘 시간의 값과, 그것을 막는 데 드는 값을 견줘 보세요.', NULL, NULL, '[]', 'choice', '["둘 다 다른 지역에 똑같은 규모로 늘 켜 둔다. 같은 회사의 시스템이니 대비도 같은 수준으로 맞추는 편이 관리하기 쉽다", "휴가 신청은 다른 지역에 백업만 두고, 결제는 다른 지역에 늘 켜져 데이터를 따라오는 서버를 둔다", "둘 다 백업만 둔다. 지역 전체가 멈추는 일은 몇 년에 한 번뿐이다", "휴가 신청은 두 지역에서 함께 돌리고, 결제는 중요하니 익숙한 한 지역에서만 돌린다"]', 1, '백업에서 되살리면 몇 시간, 늘 켜진 대기 서버로 넘기면 몇 분입니다. 값은 거꾸로 몇 배 차이입니다. 결제는 한 시간에 12억 원이 걸려 있으니 대기 서버의 값이 아깝지 않고, 휴가 신청은 하루 멈춰도 거의 잃는 것이 없습니다.

- 똑같이 맞추면 휴가 신청에 쓸 돈이 결제의 연습에 쓰이지 못합니다.
- 몇 년에 한 번이어도 결제는 그 한 번이 5분을 넘으면 계약을 어깁니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1978 AND order_index = 1);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1978, 2, '빛도 느리다', '서울과 버지니아 사이의 왕복은 약 180ms 입니다. 화면 하나를 여는 데 앱이 DB 에 차례로 8번 묻습니다. 앱을 버지니아에도 두었지만 DB 는 서울에만 있습니다.', '한 번 물을 때마다 바다를 건너갔다 옵니다. 앞의 답이 와야 다음 것을 묻습니다.', NULL, NULL, '[]', 'fill', '["1,440ms", "180ms", "한 번만", "여덟 번", "앱은 데이터 가까이에 둔다", "앱은 언제나 사용자 가까이에 둔다"]', NULL, '앱을 사용자 가까이 옮겼는데 **1.44초로 더 느려졌습니다**. 앱과 DB 는 여러 번 말을 주고받고, 앱과 사용자는 한두 번 주고받기 때문입니다. 버지니아 사용자를 정말 빠르게 하려면 그 지역에서 읽을 데이터의 사본까지 함께 두거나, 모두에게 같은 것(사진, 첫 화면)을 CDN 에 둡니다.', '[0, 2, 4]', '버지니아의 앱이 화면 하나를 만드는 데 DB 를 오가는 시간만 180 × 8 = {0}. 앱을 서울에 두고 사용자만 버지니아에 있으면 바다는 {1} 건넌다. 그러니 {2}', NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1978 AND order_index = 2);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1978, 3, '남은 지역에서 무엇을 끌까', '두 지역이 트래픽을 반씩 받고, 저마다 서버 사용률이 70% 입니다. 내역은 결제 20%, 상품 보기 24%, 추천 16%, 실시간 통계 10% 입니다. 한 지역이 멈추면 남은 지역의 내역이 모두 두 배가 됩니다. 서버 한 대는 90% 까지만 약속한 응답 시간을 지킵니다. 서버를 더 살 돈은 없습니다. 멈춘 순간 무엇을 끄도록 정해 둘까요?', '두 배가 되면 합이 140% 입니다. 90% 아래로 내리려면 50% 넘게 덜어 내야 합니다.', NULL, NULL, '[]', 'choice', '["추천만 끈다. 가장 무거운 덤이니 이것 하나면 충분하고 통계는 남는다", "아무것도 끄지 않는다. 클라우드의 자동 확장이 1분 안에 모자란 만큼을 채워 준다", "상품 보기를 끈다. 가장 큰 덩어리라 하나만 꺼도 된다", "추천과 실시간 통계를 함께 끈다"]', 3, '140 − 32 − 20 = **88%** 입니다. 결제와 상품 보기가 살아 있으니 손님은 살 수 있습니다.

- 추천만 끄면 140 − 32 = 108% 로 여전히 넘칩니다.
- 상품 보기를 끄면 140 − 48 = 92% 로 조금 넘치고, 무엇보다 살 물건을 볼 수 없습니다.
- 같은 순간에 다른 회사들도 남은 지역에서 서버를 찾습니다. 늘어난다는 보장이 없고, 늘어나는 몇 분 사이에 이미 멈춥니다.

끄는 스위치는 평소에 눌러 봐야 합니다. 추천을 껐더니 상품 화면까지 오류가 나는 일을 장애 날 처음 알게 되면 늦습니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1978 AND order_index = 3);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1978, 4, '데이터가 도착하기 전에 죽는다', '주문 DB 를 다른 지역으로 비동기로 복제합니다. 평소에 2초 늦습니다. 지역이 통째로 멈추면 마지막 2초의 주문 약 100건이 사라집니다. "한 건도 잃으면 안 된다" 는 요구가 새로 왔습니다. 사실대로 말하면 무엇일까요?', '한 건도 잃지 않으려면 손님에게 "주문됐습니다" 라고 말하기 전에 무엇이 끝나 있어야 하나요?', NULL, NULL, '[]', 'choice', '["복제 서버를 더 좋은 것으로 바꾸면 2초를 0 으로 만들 수 있습니다. 네트워크 비용만 조금 더 들고 주문 속도는 그대로입니다", "불가능합니다. 지역이 다르면 언제나 몇 초는 잃습니다. 어떤 회사도 풀지 못한 문제라 요구를 거두어 달라고 해야 합니다", "두 지역이 모두 받은 뒤에 답하면 됩니다. 대신 주문마다 왕복만큼 느려지고, 한쪽이 멈출 때의 규칙도 정해야 합니다", "1분마다 백업하면 됩니다. 잃는 것이 많아야 1분치입니다"]', 2, '잃지 않으려면 **답하기 전에** 두 곳에 있어야 하고, 그 값은 주문마다의 왕복 시간입니다. 가까운 지역이면 몇 ms, 바다 건너면 100ms 가 넘습니다. 그리고 상대 지역이 멈췄을 때 주문을 거절할지, 그동안만 한 곳에 적을지도 정해야 합니다. 뒤쪽을 고르면 그사이에는 "한 건도" 가 아닙니다.

- 비동기인 한 늦음을 줄일 수는 있어도 0 은 되지 않습니다.
- 잃은 100건을 앱의 기록이나 결제 회사의 기록에서 되살리는 방법도 있습니다. 모든 데이터가 아니라 주문만 두 곳에 적는 방법도 좋습니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1978 AND order_index = 4);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1978, 5, '주소를 바꿨는데 아직도 온다', '서울 지역이 멈춰 DNS 의 주소를 도쿄로 바꿨습니다. DNS 의 유효 시간은 60초입니다. 10분이 지났는데도 요청의 8% 가 서울의 옛 주소로 갑니다. 이 일을 어떻게 받아들이고 설계에 넣어야 할까요?', '60초를 지키는 것은 누구인가요? 우리가 고칠 수 없는 곳에도 옛 주소가 남아 있을까요?', NULL, NULL, '[]', 'choice', '["DNS 가 고장 났다. 유효 시간을 1초로 줄이면 전 세계의 모든 기기가 1초 안에 새 주소로 바꾸므로, 앱이나 입구를 따로 손볼 것은 없다", "유효 시간을 지키지 않는 기기와 오래 열린 연결이 있다. 앱은 실패하면 주소를 다시 묻고, 두 지역 앞에 같은 주소의 입구를 두는 것도 생각한다", "도쿄의 서버가 모자라 요청이 되돌아온 것이다. 서버를 늘린다", "있을 수 없는 일이니 서울이 아직 살아 있는 것이다. 되돌린다"]', 1, '60초는 부탁이지 강제가 아닙니다. 어떤 통신사와 앱은 더 오래 기억하고, 이미 열어 둔 연결은 주소를 다시 묻지 않습니다. 우리가 만든 앱이라면 "실패하면 연결을 닫고 주소를 다시 묻기" 를 넣을 수 있고, 여러 지역이 같은 주소로 받는 전역 로드밸런서를 쓰면 주소를 바꾸는 일 자체가 없어집니다.

- 1초로 줄이면 평소의 DNS 질문이 크게 늘고, 지키지 않는 기기는 여전히 지키지 않습니다.

RTO 를 셈할 때 "DNS 60초" 라고 적지 말고, 연습에서 **99% 가 옮겨 온 시각**을 재서 적으세요.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1978 AND order_index = 5);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1978, 6, '넘기는 단추가 고장 난 곳에 있었다', '서울 지역이 멈췄을 때 도쿄로 넘기는 자동화 도구를 만들었습니다. 정말 서울이 멈춘 날, 도구가 돌지 않았습니다. 도구가 **서울의 서버**에 있었고, 로그인도 서울의 인증 서버를 거쳐야 했습니다. 여기서 배울 원칙은 무엇일까요?', '구명조끼를 어디에 두어야 할까요?', NULL, NULL, '[]', 'choice', '["복구에 쓰는 것은 고장 날 수 있는 곳의 바깥에 두고, 그곳 없이 도는지 연습으로 확인한다", "자동화는 믿을 수 없으니 언제나 사람이 손으로 넘긴다. 손으로 하면 어떤 상황에서도 도구가 고장 날 일이 없다", "서울의 서버를 더 튼튼하게 만들어 멈추지 않게 한다", "도구를 두 벌로 만들어 서울의 서로 다른 건물에 둔다"]', 0, '복구 도구, 계획서, 연락처, 로그인, 상태를 보는 화면까지 **고장 난 곳에 기대지 않아야** 합니다. 계획서가 서울의 위키에만 있어 못 읽었다는 이야기가 흔합니다. 이런 숨은 기댐은 그림에서는 안 보이고 연습에서만 드러납니다.

- 손으로 넘기더라도 그 사람이 로그인할 곳이 필요합니다.
- 서울의 두 건물은 지역 전체가 멈추면 함께 멈춥니다. 건물 하나의 고장에는 도움이 됩니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1978 AND order_index = 6);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1978, 7, '넘기기 연습을 처음 하는 순서', '다른 지역으로 넘기는 연습을 처음 합니다. 손님에게 줄 수 있는 피해가 작은 것부터 시작하고, 되돌아오는 것까지 해 보며, 잰 시간을 계획서에 적습니다.', '손님의 요청이 전혀 가지 않는 연습이 가장 먼저입니다. 넘어간 다음에는 무엇을 더 해 봐야 할까요?', NULL, NULL, '[]', 'order', '["한가한 새벽에 전체를 넘겨 본다", "걸린 시간과 막힌 곳을 계획서에 고쳐 적는다", "대기 지역에 시험용 요청만 보내 화면이 뜨는지 본다", "진짜 손님의 읽기 요청 1% 를 대기 지역으로 보내 본다", "원래 지역으로 되돌아온다"]', NULL, '되돌아오기를 연습에서 자주 뺍니다. 넘어가 있는 동안 대기 지역에 새 주문이 쌓이므로, **되돌아오는 것이 넘어가는 것보다 어렵습니다**. 새 주문을 원래 지역으로 거꾸로 복제한 뒤에 돌아와야 합니다.

평소에도 1% 를 늘 대기 지역으로 보내 두면, 넘기는 날이 처음 쓰는 날이 되지 않습니다.', '[2, 3, 0, 4, 1]', NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1978 AND order_index = 7);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1978, 8, '지역을 하나 더 늘리면 더 안전할까', '사용자가 모두 한국에 있는 서비스입니다. 지금까지 5년 동안의 장애 20건을 보니 배포 실수 11건, 설정 실수 5건, DB 과부하 3건, 건물 정전 1건입니다. 지역 장애는 없었습니다. "안정성을 위해 지역을 둘로 늘리자" 는 제안에 무엇이라고 답할까요?', '20건 가운데 지역이 둘이었다면 막았을 것은 몇 건인가요?', NULL, NULL, '[]', 'choice', '["찬성한다. 지역이 둘이면 20건 모두 다른 지역으로 넘겨서 피할 수 있었을 것이고 앞으로의 장애도 절반으로 준다", "반대한다. 지역 장애는 일어나지 않는다", "배포와 설정을 조금씩 내보내고 바로 되돌리는 데 먼저 쓴다. 지역은 백업을 다른 곳에 두는 것부터 시작한다", "지역을 셋으로 늘려야 한다. 둘로는 과반을 만들 수 없다"]', 2, '20건 가운데 16건이 **우리가 바꾸다가** 낸 장애입니다. 지역이 둘이어도 같은 배포가 양쪽에 나가면 함께 멈춥니다. 게다가 지역이 둘이면 바꿀 것과 어긋날 것이 늘어납니다. 지금까지의 장애를 막는 데는 1%, 10%, 100% 로 나눠 내보내기와 1분 안에 되돌리기가 훨씬 값집니다.

- 지역 장애는 드물지만 일어납니다. 다른 지역에 백업을 두면 적은 돈으로 "회사가 사라지는 일" 은 막습니다. 거기서부터 필요한 만큼 올립니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1978 AND order_index = 8);
