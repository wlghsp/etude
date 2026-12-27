-- 세트 1831. 여러 번 실행해도 안전하다 (NOT EXISTS 가드). 원본: scripts/content-gen 의 세트 정의(502~504 는 gen_pilot_sets.py, 그 밖은 new_sets/set1831.py). 새 설치는 02_content_snapshot.sql. docs/specs/spec_pilot_gap_sets.md
INSERT INTO quest_set (id, title, description, sandbox_type, category)
SELECT 1831, '프로세스와 메모리: 정의 다음에 오는 질문', '"프로세스와 스레드의 차이는요?" 다음에 오는 질문을 다룹니다. 외운 정의가 아니라 상황에 대어 까닭을 말하는 연습입니다.', 'quiz', '코딩 인터뷰'
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest_set WHERE id = 1831);
UPDATE quest_set SET display_order = 1033, unit_id = (SELECT id FROM unit WHERE id = 226), icon = '🧵' WHERE id = 1831;
ALTER TABLE quest_set ADD COLUMN IF NOT EXISTS use_case VARCHAR(255) NULL;
UPDATE quest_set SET use_case = '서버가 느리거나 값이 가끔 틀릴 때, 계산이 많은 것인지 기다림이 많은 것인지 갈라서 이야기할 수 있어요.' WHERE id = 1831;

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1831, 1, '탭마다 프로세스', '"스레드가 메모리를 함께 써서 더 가볍습니다" 라고 답했더니 면접관이 묻습니다. "그럼 웹 브라우저는 왜 무거운 **프로세스**로 탭을 나눌까요?"', '한 탭이 잘못된 메모리를 건드려 죽는다고 생각해 보세요. 스레드로 나눴다면 다른 탭은 어떻게 되나요?', NULL, NULL, '[]', 'choice', '["프로세스로 나누면 탭끼리 그림과 글을 함께 쓰기 쉽다", "프로세스를 새로 만드는 것이 스레드보다 더 빠르다", "한 탭이 죽거나 뚫려도 다른 탭까지 번지지 않는다", "스레드는 한 프로그램에서 몇 개밖에 만들 수 없다"]', 2, '메모리를 함께 쓰는 것은 장점이면서 **약점**입니다. 스레드 하나가 메모리를 망가뜨리면 모두 죽고, 나쁜 사이트가 옆 탭의 비밀번호를 읽을 수도 있습니다. 브라우저는 메모리를 더 쓰더라도 벽을 세우는 쪽을 골랐습니다. 차이를 외운 뒤에는 "그래서 언제 이쪽을 고르나" 까지 준비하세요.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1831 AND order_index = 1);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1831, 2, '두 스레드가 1,000번씩', '`count` 는 0 에서 시작합니다. 스레드 두 개가 저마다 아래를 **1,000번** 되풀이합니다. 잠금은 없습니다.

```
읽기: x = count
더하기: x = x + 1
쓰기: count = x
```

둘 다 끝났을 때 `count` 가 될 수 있는 **가장 작은 값**은 얼마일까요?', '1,000 이라고 생각했다면 한 번 더 보세요. 한 스레드가 읽어 놓고 아주 오래 멈춰 있으면, 그 사이에 한 일은 모두 어떻게 되나요? 두 스레드가 서로에게 한 번씩 그렇게 한다면요?', NULL, NULL, '[]', 'choice', '["2000", "2", "1000", "1001"]', 1, '**2** 까지 내려갑니다. ① 가가 0 을 읽고 멈춘다. ② 나가 999번을 끝낸다. ③ 가가 1 을 쓴다. 나의 999번이 사라졌다. ④ 나가 마지막으로 1 을 읽고 멈춘다. ⑤ 가가 남은 999번을 끝낸다. ⑥ 나가 2 를 쓴다. 실제로는 드물지만 "조금 모자라게 나온다" 고 믿으면 안 되는 까닭입니다. 읽고 쓰는 사이를 잠그거나 한 번에 더하는 명령을 씁니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1831 AND order_index = 2);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1831, 3, '스레드를 800개로', '코어가 8개인 서버에서 스레드 8개로 일합니다. 면접관이 묻습니다. "스레드를 800개로 늘리면 100배 빨라지나요?" 가장 나은 답은 무엇인가요?', '그림을 줄이는 일과, 다른 서버의 답을 1초씩 기다리는 일을 나눠 생각해 보세요. 기다리는 동안 코어는 무엇을 하나요?', NULL, NULL, '[]', 'choice', '["계산이 대부분이면 그대로이고, 기다림이 많으면 빨라집니다", "코어가 8개라 어떤 일이든 8개를 넘으면 느려지기만 합니다", "메모리만 넉넉하면 스레드 수만큼 거의 비례해 빨라집니다", "운영체제가 알아서 나눠 주니 해 보기 전에는 알 수 없습니다"]', 0, '계산만 하는 일은 코어 8개가 이미 꽉 차 있어, 늘려도 번갈아 앉는 비용만 듭니다. **기다리는 일**이라면 기다리는 동안 코어가 놀고 있으니 더 받을 수 있습니다. "무슨 일을 하는 스레드인가요?" 라고 되묻는 것이 이 질문의 핵심입니다. (보통의 파이썬은 한 번에 스레드 하나만 셈을 해서, 계산은 프로세스를 늘려야 합니다.) 기다림이 많을 때도 스레드마다 드는 메모리와 상대 서버가 버틸 양이 한도가 됩니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1831 AND order_index = 3);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1831, 4, '서로 기다리는 두 이체', '계좌 이체는 보내는 계좌를 잠그고, 받는 계좌를 잠근 뒤 돈을 옮깁니다. 가에서 나로, 나에서 가로 가는 이체가 동시에 시작되면 영원히 멈출 수 있습니다. 어떻게 고칠까요?', '첫 이체는 가를 쥐고 나를 기다리고, 둘째 이체는 나를 쥐고 가를 기다립니다. 둘이 같은 것부터 잡으려 했다면요?', NULL, NULL, '[]', 'choice', '["잠그는 시간을 줄이도록 돈을 옮기는 코드를 빠르게 한다", "받는 계좌를 먼저 잠그고 보내는 계좌를 나중에 잠근다", "잠그기 전에 상대 계좌가 잠겼는지 한 번 살펴본다", "보내든 받든 계좌 번호가 작은 쪽부터 잠근다"]', 3, '모두가 **같은 차례**로 잡으면 서로 물고 기다리는 고리가 생기지 않습니다. 받는 쪽을 먼저 잠가도 두 이체의 방향이 반대라 똑같이 멈춥니다. 빠르게 하거나 미리 살펴보는 것은 드물게 만들 뿐이고, 드문 버그는 찾기가 더 어렵습니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1831 AND order_index = 4);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1831, 5, '무엇이 바닥났나', '서버가 이상합니다. 증상마다 **먼저 의심할 것**을 고르세요.', '느리다고 다 같은 느림이 아닙니다. 코어가 바쁜지 노는지부터 가릅니다.', NULL, NULL, '[]', 'fill', '["다 쓴 것을 목록에 계속 담아 두는 코드", "한꺼번에 몰린 손님", "끝없이 도는 반복이나 무거운 셈", "스레드가 너무 적은 메모리를 받은 것", "DB나 잠금을 기다리는 일"]', NULL, '느린데 **CPU 가 놀고 있다면** 무엇인가를 기다리는 것입니다. 기다리는 곳이 DB 라면 앱 서버를 늘리거나 코드를 빠르게 해도 그대로입니다. 메모리가 며칠에 걸쳐 느는 것은 요청마다 조금씩 놓지 않는 것이 있다는 뜻입니다. 다시 켜면 나아졌다가 되풀이됩니다.', '[2, 4, 0]', '요청은 몇 개 없는데 CPU 100% → {0}
CPU 5%, 그런데도 응답이 느리다 → {1}
CPU 는 보통, 메모리가 며칠에 걸쳐 늘다 죽는다 → {2}', NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1831 AND order_index = 5);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1831, 6, '받았다는데 왜 죽나', '메모리 8GB 인 리눅스 서버에서 6GB 를 쓰고 있습니다. 프로그램이 4GB 를 더 달라고 했더니 **성공**했고, 한참 잘 돌다가 데이터를 채우던 중에 죽었습니다. 왜 그럴까요?', '식당이 예약을 자리보다 많이 받는 것과 비슷합니다. 자리가 정말 필요해지는 때는 언제인가요?', NULL, NULL, '[]', 'choice', '["남은 2GB 를 두 프로그램이 똑같이 나눠 가졌기 때문에", "달라고 할 때는 약속만 하고, 실제 메모리는 쓸 때 붙여서", "4GB 를 넘게 쓰면 프로그램을 끄는 것이 기본 규칙이라서", "성공했다는 답이 잘못 나온 운영체제의 버그였기 때문에"]', 1, '리눅스는 보통 **주소만 먼저** 주고 진짜 메모리는 그 자리를 처음 쓸 때 붙입니다. 달라고만 하고 안 쓰는 프로그램이 많아서입니다. 모두가 정말 쓰기 시작해 바닥나면 운영체제가 프로그램 하나를 골라 끝냅니다. 그래서 "할당은 성공했으니 메모리 문제는 아니다" 라고 말하면 안 됩니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1831 AND order_index = 6);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1831, 7, '한 줄로 일하는 서버', '스레드 하나가 요청을 번갈아 돌보는 서버가 있습니다. DB 를 기다리는 요청은 내려놓고 다른 요청을 보므로, 1,000명도 거뜬합니다. 여기에 **3초 동안 계산만** 하는 요청이 하나 들어오면 어떻게 되나요?', '이 서버가 다른 요청으로 넘어가는 것은 언제인가요? 계산하는 동안 그런 때가 있나요?', NULL, NULL, '[]', 'choice', '["그동안 다른 요청도 모두 답을 받지 못하고 기다린다", "그 요청만 3초가 걸리고 나머지는 평소처럼 답을 받는다", "기다리는 요청이 많을수록 계산이 3초보다 더 느려진다", "계산이 너무 길어 서버가 그 요청을 스스로 거절한다"]', 0, '이런 서버는 **기다릴 때만** 손을 바꿉니다. 계산은 기다림이 아니라 3초 내내 손을 놓지 않습니다. 한 사람 때문에 모두가 멈춥니다. 무거운 계산은 다른 프로세스에 맡기고 결과를 기다리게 만듭니다. "비동기라서 빠릅니다" 라고만 답하면 바로 이 질문이 옵니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1831 AND order_index = 7);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1831, 8, '개념을 묻는 질문에 답하는 차례', '"컨텍스트 스위칭이 무엇인가요?" 에 대한 답이 다섯 문장으로 나뉘어 있습니다. **앞 문장만 듣고도 다음 문장을 알아들을 수 있는** 차례로 놓으세요.', '듣는 사람은 첫 문장으로 알고 있는지 가늠하고, 뒤로 갈수록 써 본 사람인지 가늠합니다.', NULL, NULL, '[]', 'order', '["대신 하던 자리를 적어 두고 다시 읽어 오는 시간이 듭니다", "그래서 계산하는 스레드가 코어보다 훨씬 많으면 손해입니다", "덕분에 코어보다 많은 일을 번갈아 돌볼 수 있습니다", "저도 스레드를 200개로 늘렸다가 느려져 16개로 줄였습니다", "코어가 하던 일을 멈추고 다른 스레드로 바꿔 타는 것입니다"]', NULL, '**무엇 → 왜 → 대가 → 언제 문제가 되나 → 겪은 일**입니다. 첫 문장에서 멈추면 외운 것인지 아는 것인지 알 수 없습니다. **대가**와 **언제 문제가 되나**까지 말하면 꼬리 질문 두 개를 먼저 답한 셈입니다. 모두 30초면 됩니다. 겪은 일이 없으면 지어내지 말고 네 번째 문장에서 끝내세요.', '[4, 2, 0, 1, 3]', NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1831 AND order_index = 8);
