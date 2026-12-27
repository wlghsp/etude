-- 세트 1832. 여러 번 실행해도 안전하다 (NOT EXISTS 가드). 원본: scripts/content-gen 의 세트 정의(502~504 는 gen_pilot_sets.py, 그 밖은 new_sets/set1832.py). 새 설치는 02_content_snapshot.sql. docs/specs/spec_pilot_gap_sets.md
INSERT INTO quest_set (id, title, description, sandbox_type, category)
SELECT 1832, '네트워크와 웹: 주소창 질문 다음에 오는 질문', '"주소창에 주소를 치면 무슨 일이 일어나나요?" 와 그 뒤에 오는 질문들입니다. 왕복을 세어 보고, 다시 보내도 되는지, 누가 막은 것인지 따져 봅니다.', 'quiz', '코딩 인터뷰'
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest_set WHERE id = 1832);
UPDATE quest_set SET display_order = 1034, unit_id = (SELECT id FROM unit WHERE id = 226), icon = '🌐' WHERE id = 1832;
ALTER TABLE quest_set ADD COLUMN IF NOT EXISTS use_case VARCHAR(255) NULL;
UPDATE quest_set SET use_case = '느린 페이지나 막힌 요청을 만났을 때, 어느 구간의 일인지 나눠 설명하고 다시 보내도 되는지 판단할 수 있어요.' WHERE id = 1832;

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1832, 1, '끝이 없는 질문', '"주소창에 주소를 치면 화면이 나올 때까지 무슨 일이 일어나나요?" 키보드 신호부터 화면 그리기까지 말하자면 한 시간도 모자랍니다. 어떻게 시작할까요?', '면접관은 네트워크 팀일 수도, 화면을 만드는 팀일 수도 있습니다. 어디가 궁금한지 어떻게 알 수 있을까요?', NULL, NULL, '[]', 'choice', '["가장 잘 아는 부분만 골라 그것을 끝까지 말한다", "하나도 빠뜨리지 않게 키보드부터 차례로 말한다", "범위가 너무 넓으니 질문을 바꿔 달라고 말한다", "전체를 서너 문장으로 훑고 어디를 더 볼지 묻는다"]', 3, '짧게 전체를 훑으면 **큰 그림을 안다는 것**이 먼저 전해지고, 면접관이 고른 곳에 시간을 쓸 수 있습니다. 잘 아는 부분만 말하면 나머지를 모르는 것인지 뺀 것인지 알 수 없습니다. 넓은 질문은 대개 이렇게 다룹니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1832 AND order_index = 1);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1832, 2, '처음 가는 https 사이트', '한 번도 가 본 적 없는 `https://` 사이트를 엽니다. **앞의 일이 끝나야 뒤의 일을 할 수 있는** 차례로 놓으세요.', '어디로 갈지 알아야 연결하고, 연결이 있어야 암호를 정하고, 암호를 정해야 요청을 보냅니다.', NULL, NULL, '[]', 'order', '["받은 HTML 에서 필요한 그림과 글꼴을 찾아 또 요청한다", "이름으로 서버의 IP 주소를 알아낸다", "페이지를 달라는 HTTP 요청을 보낸다", "그 주소의 서버와 TCP 연결을 맺는다", "인증서를 확인하고 암호를 정한다(TLS)"]', NULL, '외우는 대신 **왜 그 차례인가**를 말하세요. 암호를 정하기 전에 요청을 보내면 누구나 볼 수 있습니다. 여기서 꼬리 질문이 나옵니다. "두 번째 방문은 왜 빠른가요?" 앞의 세 가지를 기억해 두거나 이어 쓰기 때문입니다. TCP 대신 QUIC 을 쓰는 HTTP/3 은 가운데 둘을 한 번에 합니다.', '[1, 3, 4, 2, 0]', NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1832 AND order_index = 2);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1832, 3, '바다 건너의 첫 요청', '서버까지 갔다 오는 데 200ms 가 걸립니다. IP 주소는 이미 알고, 서버는 요청을 받자마자 답합니다. TCP 연결에 왕복 한 번, TLS 1.3 에 한 번이 듭니다. **새로 연결해** 첫 답을 받기까지 얼마나 걸리나요?', '연결과 암호 정하기가 끝난 다음에야 요청이 떠납니다. 그 요청도 갔다 와야 합니다.', NULL, NULL, '[]', 'choice', '["200ms", "600ms", "400ms", "800ms"]', 1, '왕복 **세 번, 600ms** 입니다. 서버가 0초 만에 답해도 그렇습니다. 연결을 끊지 않고 다시 쓰면 다음 요청은 200ms 입니다. 그래서 먼 곳의 사용자에게는 코드를 빠르게 하는 것보다 왕복을 줄이거나 서버를 가까이 두는 것이 큽니다. "느리다" 는 말을 들으면 셈과 거리를 나눠 보세요.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1832 AND order_index = 3);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1832, 4, '늦게 온 조각', '"TCP 는 빠짐없이 도착하게 해 주는데, 영상 **통화**에는 왜 UDP 를 많이 쓰나요?" 가장 나은 답은 무엇인가요?', '0.5초 전의 목소리 조각이 빠졌습니다. 다시 받아서 지금 틀면 어떻게 들릴까요?', NULL, NULL, '[]', 'choice', '["다시 보내 받아도 이미 지나간 순간이라 쓸 곳이 없어서", "UDP 로 보내면 조각이 중간에 사라지는 일이 거의 없어서", "영상은 크기가 커서 TCP 로는 한 번에 담을 수 없어서", "UDP 는 암호화가 들어 있어 통화 내용이 새지 않아서"]', 0, 'TCP 는 빠진 조각이 올 때까지 뒤의 것을 **붙잡아 둡니다.** 통화에서는 조금 깨져도 지금 것을 듣는 편이 낫습니다. 반대로 영화를 볼 때는 몇 초 미리 받아 두면 되니 TCP 도 잘 씁니다. "UDP 가 빠르니까" 보다 **무엇을 포기해도 되는지**로 답하면 다음 질문이 두렵지 않습니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1832 AND order_index = 4);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1832, 5, '답이 안 온 결제', '결제 요청을 보냈는데 30초가 지나도 답이 없어 연결을 끊었습니다. 다시 보내도 될까요?', '요청이 가다가 사라진 것과, 결제는 되었는데 **답이** 오다가 사라진 것을 보낸 쪽에서 구별할 수 있나요?', NULL, NULL, '[]', 'choice', '["답이 없었으니 결제가 안 된 것이라 다시 보내도 된다", "두 번 빠질 수 있으니 다시는 보내지 말고 실패로 끝낸다", "30초보다 오래 기다리게 바꾸면 이 걱정은 사라진다", "같은 요청임을 알 수 있는 번호를 붙였을 때만 다시 보낸다"]', 3, '보낸 쪽은 **됐는지 안 됐는지 모릅니다.** 이것이 네트워크의 가장 성가신 점입니다. 요청마다 번호를 붙이고 서버가 "이 번호는 이미 처리했다" 고 알아보면 몇 번을 보내도 한 번만 빠집니다. 실패로 끝내 버리면 돈은 나갔는데 주문은 없는 일이 생깁니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1832 AND order_index = 5);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1832, 6, '받은 쪽이 할 일', '내 프로그램이 다른 서버를 불렀더니 이런 답이 왔습니다. **다음에 할 일**을 고르세요.', '4 로 시작하면 보낸 쪽, 5 로 시작하면 받은 쪽의 일입니다. 그대로 다시 보내서 나아질 것은 무엇인가요?', NULL, NULL, '[]', 'fill', '["로그인을 다시 해 새 토큰으로 보낸다", "같은 요청을 될 때까지 쉬지 않고 보낸다", "조금씩 더 기다렸다 다시 보낸다", "보내는 코드를 고친다", "상대 서버에 새 계정을 만들어 달라고 한다"]', NULL, '400 은 몇 번을 보내도 400 입니다. 여기에 재시도를 걸면 서로 헛일만 합니다. 503 은 기다리면 나아질 수 있지만, 쉬지 않고 보내면 **겨우 일어나는 서버를 다시 쓰러뜨립니다.** 기다리는 시간을 늘려 가며, 여럿이 한꺼번에 몰리지 않게 조금씩 어긋나게 보냅니다.', '[3, 0, 2]', '400 (요청의 모양이 틀림) → {0}
401 (누구인지 모름) → {1}
503 (지금은 받을 수 없음) → {2}', NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1832 AND order_index = 6);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1832, 7, '훔친 토큰', '로그인하면 이름과 만료 시각에 서명을 붙인 토큰을 줍니다. 서버는 서명만 확인하고 **아무것도 저장하지 않습니다.** 면접관이 묻습니다. "토큰을 도둑맞았어요. 지금 당장 그 토큰만 막아 주세요."', '도둑이 들고 온 토큰의 서명은 맞나요, 틀리나요? 서버는 진짜와 도둑을 무엇으로 구별하나요?', NULL, NULL, '[]', 'choice', '["비밀번호를 바꾸면 그 순간부터 서명이 맞지 않게 된다", "저장해 둔 것이 없어 못 막으니, 막을 목록이 따로 필요하다", "토큰의 만료 시각을 서버에서 지금으로 고쳐 주면 된다", "서명이 있으니 도둑맞은 토큰은 원래부터 쓸 수 없다"]', 1, '서명은 **서버가 만든 것**이라는 뜻일 뿐, 지금 든 사람이 누구인지는 말해 주지 않습니다. 저장하지 않아 가벼운 대신 한 장만 무르는 것을 못 합니다. 서명 열쇠를 바꾸면 모두가 로그아웃됩니다. 그래서 수명을 짧게 하고 막을 목록을 조금만 둡니다. 장점을 말했다면 그 장점이 만든 약점까지 준비하세요.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1832 AND order_index = 7);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1832, 8, 'curl 은 되는데', '`shop.example` 의 화면에서 `api.example` 을 불렀더니 브라우저가 CORS 오류를 냅니다. 같은 주소를 터미널의 `curl` 로 부르면 잘 됩니다. 서버 기록에는 **두 번 모두 200** 으로 답했다고 남아 있습니다. 무슨 뜻인가요?', '서버는 상대가 브라우저인지 curl 인지 가리지 않고 답했습니다. 그 답을 화면의 코드에 주지 않은 것은 누구인가요?', NULL, NULL, '[]', 'choice', '["브라우저가 다른 사이트의 응답을 화면 코드에 안 준다", "서버가 브라우저에서 온 요청만 골라 거절하고 있다", "curl 은 방화벽을 지나지 않는 다른 길로 요청을 보낸다", "브라우저가 쓰는 HTTP 버전을 서버가 알아듣지 못한다"]', 0, '막은 것은 **브라우저**입니다. 내가 로그인한 은행의 화면을 다른 사이트의 코드가 몰래 읽지 못하게 하려는 규칙입니다. 허락은 서버가 응답에 적어 줍니다. curl 에는 그런 규칙이 없으니 **CORS 는 API 를 지키는 자물쇠가 아닙니다.** "CORS 를 막아 두었으니 안전합니다" 라고 답하면 다음 질문이 아픕니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1832 AND order_index = 8);
