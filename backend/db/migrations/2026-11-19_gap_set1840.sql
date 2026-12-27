-- 세트 1840. 여러 번 실행해도 안전하다 (NOT EXISTS 가드). 원본: scripts/content-gen 의 세트 정의(502~504 는 gen_pilot_sets.py, 그 밖은 new_sets/set1840.py). 새 설치는 02_content_snapshot.sql. docs/specs/spec_pilot_gap_sets.md
INSERT INTO quest_set (id, title, description, sandbox_type, category)
SELECT 1840, '남의 코드 읽기: 무엇부터 말하고 무엇으로 시험하나', '코드를 쓰게 하는 대신 읽게 하는 면접도 있습니다. 여러 흠 가운데 먼저 말할 것을 고르고, 틀린 곳을 드러내는 테스트를 고릅니다.', 'quiz', '코딩 인터뷰'
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest_set WHERE id = 1840);
UPDATE quest_set SET display_order = 1006, unit_id = (SELECT id FROM unit WHERE id = 221), icon = '🔬' WHERE id = 1840;
ALTER TABLE quest_set ADD COLUMN IF NOT EXISTS use_case VARCHAR(255) NULL;
UPDATE quest_set SET use_case = '동료의 변경을 볼 때 이름이나 빈칸보다 사고로 이어질 곳부터 짚고, 적은 테스트로 버그를 드러낼 수 있어요.' WHERE id = 1840;

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1840, 1, '무엇부터 말할까', '리뷰해 달라며 이 코드를 보여 줍니다. 할 말이 여러 가지입니다. **가장 먼저** 말할 것은 무엇인가요?

```python
def find_user(name):
    q = "SELECT * FROM users WHERE name = ''" + name + "''"
    x = db.query(q)[0]
    return x
```', '그대로 내보냈을 때 가장 크게 다치는 것은 무엇인가요? 나머지는 내일 고쳐도 됩니다.', NULL, NULL, '[]', 'choice', '["`x` 라는 이름으로는 무엇이 담겼는지 알 수 없다", "`SELECT *` 라서 쓰지 않는 칸까지 모두 읽어 온다", "함수가 무엇을 하는지 적은 설명이 한 줄도 없다", "`name` 에 따옴표를 넣으면 다른 쿼리로 바뀐다"]', 3, '남이 넣은 글이 **쿼리의 일부**가 되면 모든 사용자의 정보가 나갈 수 있습니다. 값은 따로 넘겨야 합니다. 다음은 없는 이름일 때 `[0]` 에서 멈추는 것이고, 이름과 설명은 맨 뒤입니다. 넷 다 맞는 말이지만 면접관은 **차례**를 봅니다. 이름부터 말하면 위험을 못 본 것처럼 들립니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1840 AND order_index = 1);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1840, 2, '환영합니다, 그런데', '가입을 처리하는 코드입니다. 평소에는 잘 됩니다. 어떤 일이 걱정되나요?

```python
def sign_up(form):
    user = db.add(form)
    mail.send(user.email, "가입을 환영합니다")
    db.commit()      # 여기서 정말로 저장된다
```', '세 줄 가운데 하나가 실패한다고 해 보세요. 이미 한 일 가운데 되돌릴 수 없는 것은 무엇인가요?', NULL, NULL, '[]', 'choice', '["메일이 늦게 도착하면 가입한 사람이 두 명으로 저장된다", "`db.add` 가 실패해도 다음 줄로 넘어가 빈 메일이 나간다", "저장이 실패하면 계정은 없는데 환영 메일은 이미 나갔다", "`db.commit` 이 끝나기 전에는 메일 주소를 읽을 수 없다"]', 2, '저장은 실패하면 없던 일이 되지만 **보낸 메일은 거둘 수 없습니다.** 되돌릴 수 없는 일은 저장이 끝난 뒤로 옮깁니다. 그러면 이번에는 "저장은 됐는데 메일이 실패하면?" 이 남습니다. 메일은 다시 보내면 되니 이쪽이 낫습니다. 코드를 읽을 때 줄마다 **"여기서 멈추면 무엇이 반쯤 된 채 남나"** 를 물어보세요.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1840 AND order_index = 2);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1840, 3, '조용한 성공', '버튼을 누르면 늘 "저장했습니다" 가 뜨는데, 가끔 저장이 안 되어 있다고 합니다. 어느 줄 때문인가요?

```python
1  def save(doc):
2      try:
3          storage.write(doc.id, doc.text)
4      except Exception:
5          pass
6      return "저장했습니다"
```', '3번 줄이 실패하면 다음에는 몇 번 줄로 가나요? 그 사실을 누가 알게 되나요?', NULL, NULL, '[]', 'choice', '["3번. 같은 번호의 글이 있으면 겹쳐 쓰기 때문", "5번. 실패를 버리고 그대로 지나가기 때문", "6번. 저장이 끝나기도 전에 먼저 답을 하기 때문", "1번. 글이 비어 있는지 확인하지 않기 때문"]', 1, '실패를 잡아 놓고 아무것도 하지 않으니 **사용자도 개발자도 모릅니다.** 기록도 남지 않아 "가끔 안 돼요" 라는 말만 들립니다. 처리할 수 없는 실패는 잡지 말고 올려 보내거나, 잡았다면 기록하고 실패했다고 알려야 합니다. 넓게 잡는 `except` 와 `pass` 가 붙어 있으면 늘 멈춰 서서 보세요.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1840 AND order_index = 3);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1840, 4, '어떻게 말할까', '`rows[0]` 이 빈 목록에서 멈출 수 있다는 것을 찾았습니다. 동료에게 남길 말로 가장 나은 것은 무엇인가요?', '받은 사람이 되묻지 않고 바로 고칠 수 있나요? 내가 잘못 본 것일 때도 괜찮은 말인가요?', NULL, NULL, '[]', 'choice', '["없는 이름이면 여기서 멈출 것 같아요. None 을 돌려주면 어떨까요?", "여기 버그가 있네요. 올리기 전에 한 번 더 꼼꼼히 살펴봐 주세요", "저라면 이렇게 짜지 않았을 것 같은데 다시 생각해 보시면 좋겠어요", "전체적으로 좋은데 예외 처리가 조금 아쉬워요. 참고만 해 주세요"]', 0, '**언제 무슨 일이 생기는지**와 **제안**이 있습니다. "~같아요" 로 열어 두면 내가 놓친 것이 있을 때 설명을 들을 수 있습니다. "버그가 있네요" 와 "조금 아쉬워요" 는 어디가 왜 문제인지 없어 다시 물어야 하고, "저라면" 은 코드가 아니라 취향으로 들립니다. 리뷰 면접은 함께 일할 때의 말투도 봅니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1840 AND order_index = 4);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1840, 5, '테스트 하나만 고른다면', '"3만 원 **이상**이면 배송비가 없습니다" 를 이렇게 썼습니다.

```python
def shipping(total):
    return 0 if total > 30000 else 3000
```

테스트를 하나만 쓸 수 있다면 어떤 금액을 넣을까요?', '규칙과 코드가 서로 다르게 말하는 금액이 딱 하나 있습니다.', NULL, NULL, '[]', 'choice', '["0원", "29,999원", "30,001원", "30,000원"]', 3, '`이상` 은 30,000 을 포함하는데 `>` 는 포함하지 않습니다. 나머지 세 금액은 **틀린 코드도 맞는 답**을 내니 테스트가 통과하고, 버그는 그대로 나갑니다. 테스트는 많을수록이 아니라 **틀린 코드를 떨어뜨릴수록** 좋습니다. 규칙에 이상, 이하, 넘는, 전까지가 나오면 바로 그 값을 넣으세요.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1840 AND order_index = 5);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1840, 6, '다른 사람의 가격', '회원마다 할인율이 다른 가게입니다. 셈이 오래 걸려 한 번 구한 값을 적어 둡니다. 혼자 시험할 때는 잘 되었습니다. 어떤 일이 생길까요?

```python
saved = {}
def price(item, member):
    if item not in saved:
        saved[item] = compute(item, member)
    return saved[item]
```', '할인율이 다른 두 사람이 같은 물건을 차례로 본다고 하고 따라가 보세요. 둘째 사람은 `compute` 까지 가나요?', NULL, NULL, '[]', 'choice', '["같은 물건을 볼 때마다 새로 셈해 조금도 빨라지지 않는다", "물건이 하나도 없을 때 `saved` 를 읽다가 멈춘다", "먼저 본 회원의 가격이 나중에 본 회원에게도 나간다", "회원이 늘어날수록 같은 물건의 값이 여러 번 적힌다"]', 2, '값은 **물건과 회원**으로 정해지는데 물건만 보고 찾습니다. 찾는 열쇠에 값을 정하는 것이 모두 들어 있어야 합니다. 여기서는 `(item, 할인율)` 입니다. 혼자 시험하면 늘 같은 회원이라 드러나지 않습니다. 그래서 테스트에는 **할인율이 다른 둘이 같은 물건을 차례로** 보는 경우를 넣습니다. 남의 정보가 보이는 사고도 대개 이 모양입니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1840 AND order_index = 6);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1840, 7, '어디가 터질까', '"내일이 마감인 사람에게 아침마다 알림을 보내는" 코드입니다. 테스트 상황마다 **드러낼 수 있는 문제**를 고르세요.', '코드를 보지 않고도 떠올릴 수 있는 상황입니다. 날짜, 개수, 되풀이의 가장자리를 봅니다.', NULL, NULL, '[]', 'fill', '["첫 사람을 꺼내다 멈춘다", "알림의 글자가 깨져 보인다", "똑같은 알림이 두 번 간다", "내일을 1월 32일로 셈한다", "너무 많은 사람에게 한꺼번에 보낸다"]', NULL, '"이것을 어떻게 테스트하시겠어요?" 는 자주 나오는 질문입니다. 떠오르는 대로 말하기보다 **보통 → 하나도 없음 → 가장자리 → 두 번 → 중간에 실패**의 차례로 훑으면 빠뜨리지 않습니다. 세 번째는 특히 빠지기 쉽지만 실제로는 재시도 때문에 자주 일어납니다.', '[3, 0, 2]', '오늘이 1월 31일이다 → {0}
보낼 사람이 한 명도 없다 → {1}
같은 아침에 작업이 두 번 돈다 → {2}', NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1840 AND order_index = 7);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1840, 8, '큰 변경을 읽는 차례', '파일 열 개가 바뀐 변경을 읽습니다. **앞에서 잘못되었으면 뒤는 볼 필요가 없는** 차례로 놓으세요.', '하려는 일이 틀렸다면 코드가 아무리 깔끔해도 다시 써야 합니다. 이름은 언제든 고칠 수 있습니다.', NULL, NULL, '[]', 'order', '["이름과 모양처럼 가벼운 것을 적는다", "무엇을 왜 바꾸는지 설명을 읽는다", "그 실패를 확인하는 테스트가 있는지 본다", "핵심 코드가 실패할 때 어떻게 되는지 본다", "표와 API 처럼 나중에 되돌리기 어려운 것이 맞는지 본다"]', NULL, '파일 이름 차례로 읽으면 첫 파일의 빈칸부터 지적하게 됩니다. **되돌리기 어려운 것**부터 보면 쓴 사람도 헛일을 덜 합니다. 가벼운 지적에는 "꼭 고치지 않아도 돼요" 를 붙여 무엇이 중요한지 알 수 있게 하세요.', '[1, 4, 3, 2, 0]', NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1840 AND order_index = 8);
