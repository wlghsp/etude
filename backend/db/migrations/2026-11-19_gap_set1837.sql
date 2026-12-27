-- 세트 1837. 여러 번 실행해도 안전하다 (NOT EXISTS 가드). 원본: scripts/content-gen 의 세트 정의(502~504 는 gen_pilot_sets.py, 그 밖은 new_sets/set1837.py). 새 설치는 02_content_snapshot.sql. docs/specs/spec_pilot_gap_sets.md
INSERT INTO quest_set (id, title, description, sandbox_type, category)
SELECT 1837, '시간과 점수 다루기: 20분째 제자리일 때, 틀렸다는 말만 돌아올 때', '아무도 말을 걸지 않는 시험입니다. 어느 문제부터 풀지, 제약에서 무엇을 읽을지, 틀렸다는 말만 돌아올 때 무엇을 할지 연습합니다.', 'quiz', '코딩 인터뷰'
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest_set WHERE id = 1837);
UPDATE quest_set SET display_order = 1041, unit_id = (SELECT id FROM unit WHERE id = 228), icon = '⏳' WHERE id = 1837;
ALTER TABLE quest_set ADD COLUMN IF NOT EXISTS use_case VARCHAR(255) NULL;
UPDATE quest_set SET use_case = '정답 여부만 알려 주는 시험에서도 막힌 곳을 스스로 찾아내고, 남은 시간을 점수가 될 곳에 쓸 수 있어요.' WHERE id = 1837;

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1837, 1, '20분째 제자리', '두 시간에 네 문제입니다. 한 시간이 지났고 1번을 풀었습니다. 2번은 테스트의 90%를 통과했는데 나머지 10%를 **20분째** 못 찾고 있습니다. 3번과 4번은 아직 읽지 않았습니다. 이제 무엇을 할까요?', '3번이 10분짜리 문제일 수도 있습니다. 그것을 아는 방법은 무엇인가요?', NULL, NULL, '[]', 'choice', '["2번을 그대로 두고 3번과 4번을 읽어 본다", "거의 다 왔으니 2번을 끝낸 뒤에 3번을 읽는다", "2번을 지우고 처음부터 다른 방법으로 새로 쓴다", "1번으로 돌아가 코드를 더 짧고 보기 좋게 다듬는다"]', 0, '아직 **읽지 않은 문제**의 값은 모릅니다. 3번이 쉬우면 10분에 한 문제를 얻습니다. 20분을 들인 것이 아까워 더 붙잡기 쉽지만, 그 20분은 어느 쪽을 골라도 돌아오지 않습니다. 다른 문제를 풀고 오면 안 보이던 것이 보이기도 합니다. 처음 5분에 모두 읽어 두면 이런 일이 줄어듭니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1837 AND order_index = 1);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1837, 2, '지나치기 쉬운 한 줄', '문제 글의 끝에 붙은 한 줄이 방법이나 채점을 알려 줄 때가 있습니다. 한 줄마다 **읽어 낼 것**을 고르세요.', '나머지만 달라고 하는 까닭은 무엇일까요? 답이 너무 커서입니다. 그렇게 많은 것을 하나씩 만들어 볼 수 있을까요?', NULL, NULL, '[]', 'fill', '["입력에 틀린 값이 섞여 있다", "예시와 다른 출력도 맞을 수 있다", "하나씩 만들지 말고 개수만 쌓아 간다", "꼭 맞는 값 대신 좁혀 가도 된다", "가장 큰 답만 내면 된다"]', NULL, '나머지를 달라는 것은 답이 **아주 커진다**는 뜻입니다. 경우를 세는 문제라면 하나씩 만들어 볼 수 없을 만큼 많다는 신호입니다. 아무것이나 된다는 줄을 놓치면 예시와 다르다고 맞은 코드를 고치게 됩니다. 조금 틀려도 된다면 답이 있을 범위를 절반씩 좁히는 방법을 쓸 수 있습니다. 급할수록 끝의 한두 줄을 건너뛰기 쉽습니다.', '[2, 1, 3]', '"답을 1,000,000,007 로 나눈 나머지로" → {0}
"답이 여럿이면 아무것이나" → {1}
"0.000001 보다 덜 틀리면 정답" → {2}', NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1837 AND order_index = 2);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1837, 3, '틀렸습니다, 그뿐', '예시는 모두 맞는데 제출하면 "틀렸습니다" 만 나옵니다. 어떤 입력에서 틀렸는지는 알려 주지 않습니다. 코드를 두 번 읽어도 모르겠습니다. 무엇이 가장 잘 통할까요?', '느리지만 틀릴 리 없는 답을 5분에 쓸 수 있다면, 그것으로 무엇을 할 수 있나요?', NULL, NULL, '[]', 'choice', '["틀렸을 만한 줄을 조금씩 바꿔 가며 계속 제출한다", "예시와 비슷한 크기의 입력을 몇 개 더 만들어 본다", "느린 답을 하나 더 써서 작은 입력 수백 개로 견준다", "가장 큰 입력을 만들어 끝까지 도는지 확인한다"]', 2, '작은 무작위 입력으로 **둘의 답이 갈리는 첫 입력**을 찾으면, 길이 네댓 개짜리 반례가 손에 들어옵니다. 거기서부터는 손으로 따라가면 됩니다. 조금씩 바꿔 제출하면 우연에 기대게 되고, 틀린 제출에 벌점이 있는 시험도 있습니다. 큰 입력은 느린지만 알려 줍니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1837 AND order_index = 3);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1837, 4, '결과마다 볼 곳', '제출 결과마다 **먼저 의심할 것**을 고르세요.', '느린 것, 멈춘 것, 답이 다른 것은 까닭이 다릅니다.', NULL, NULL, '[]', 'fill', '["빈 목록이거나 너무 깊은 재귀", "같은 값이 여럿일 때의 처리", "함수 이름을 잘못 적은 것", "반복 안에 숨은 또 하나의 훑기", "예시를 그대로 옮겨 적지 않은 것"]', NULL, '반복 안의 `if x in 목록` 이나 목록 자르기는 한 줄이라 안 보이지만 **그 자체가 훑기**입니다. 실행 중 오류는 값이 하나도 없거나 하나뿐일 때 자주 납니다. 대부분 맞았다면 방법은 옳고 동점, 0, 음수 같은 가장자리가 남은 것입니다.', '[3, 0, 1]', '큰 입력에서만 시간 초과 → {0}
몇 개에서만 실행 중 오류 → {1}
대부분 맞고 몇 개만 오답 → {2}', NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1837 AND order_index = 4);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1837, 5, '묶음마다 점수가 있다', '채점이 세 묶음으로 나뉜 문제입니다. 묶음을 **모두** 맞혀야 그 점수를 줍니다.

```
30점  n ≤ 1,000
30점  n ≤ 200,000 이고 값이 모두 다름
40점  n ≤ 200,000
```

두 겹 반복으로 푸는 법과, 값이 모두 다를 때만 통하는 빠른 방법은 알겠습니다. 어떻게 낼까요?', '코드 하나 안에서 입력을 보고 다른 방법을 쓰면 안 된다는 규칙이 있나요?', NULL, NULL, '[]', 'choice', '["입력을 보고 갈라, 되는 쪽의 방법을 쓰는 코드를 낸다", "두 방법 가운데 더 많은 입력을 맞히는 하나만 골라서 낸다", "40점을 풀면 모두 맞으니 그 방법이 떠오를 때까지 기다린다", "두 겹 반복이 20만에서도 끝나도록 줄마다 빠르게 다듬는다"]', 0, '`값이 모두 다르면 빠른 방법, 아니면 두 겹 반복` 이라고 쓰면 **60점**입니다. 하나만 내면 30점입니다. 묶음의 조건은 "여기까지만 풀어도 된다" 는 안내이기도 하고, 값이 모두 다를 때의 방법을 조금 고치면 나머지로 이어지게 만든 문제가 많습니다. 먼저 60점을 내고 남은 시간에 나머지를 노리세요.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1837 AND order_index = 5);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1837, 6, '내 자리에서는 맞는데', '처음으로 두 번 나온 수를 돌려주는 코드입니다. 예시를 **하나씩** 돌리면 모두 맞는데, 제출하면 앞쪽 몇 개만 맞고 틀립니다. 까닭은 무엇일까요?

```python
seen = set()

def solution(nums):
    for x in nums:
        if x in seen:
            return x
        seen.add(x)
    return -1
```', '채점기는 프로그램을 한 번 켜 놓고 `solution` 을 테스트마다 부를 수 있습니다. 두 번째로 불릴 때 `seen` 에는 무엇이 들어 있나요?', NULL, NULL, '[]', 'choice', '["큰 입력에서는 `x in seen` 이 느려 시간이 모자란다", "두 번 나온 수가 없을 때 돌려줄 값이 빠져 있다", "채점기의 파이썬이 내 것과 달라 집합의 순서가 바뀐다", "앞 테스트에서 본 수가 `seen` 에 남아 있다"]', 3, '함수 밖에 둔 것은 부를 때마다 **비워지지 않습니다.** 앞 테스트의 수를 이미 본 것으로 여기고 틀린 답을 냅니다. `seen` 을 함수 안으로 옮기면 됩니다. "내 자리에서는 되는데" 싶으면 예시 두 개를 한 번에 이어서 불러 보세요. 서버에서도 요청끼리 값이 섞이는 사고가 같은 까닭으로 납니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1837 AND order_index = 6);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1837, 7, '문제 하나를 푸는 차례', '시험에서 문제 하나를 풉니다. **뒤에서 알게 되면 앞의 일을 다시 해야 하는** 것부터 놓으세요.', '다 쓴 뒤에 제약을 보고 너무 느린 것을 알면 어떻게 되나요?', NULL, NULL, '[]', 'order', '["떠오른 방법이 몇 번 도는지 어림한다", "예시와 가장자리 입력을 넣어 보고 제출한다", "제약과 돌려줄 값의 모양을 읽는다", "예시 하나를 손으로 풀어 뜻을 확인한다", "코드를 쓴다"]', NULL, '떨리면 네 번째부터 시작하게 됩니다. 앞의 세 가지는 **합쳐서 3분**이면 되고, 잘못 읽은 문제를 30분 푸는 일을 막아 줍니다. 특히 돌려줄 것이 값인지 자리인지, 없을 때 무엇인지는 쓰기 전에 짚으세요.', '[2, 3, 0, 4, 1]', NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1837 AND order_index = 7);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1837, 8, '마지막 10분', '세 문제를 냈고 4번은 반쯤 썼습니다. 10분으로는 끝낼 수 없어 보입니다. 이 시험은 지금 **예시만** 채점해 주고, 숨은 테스트는 끝난 뒤에 돌립니다. 10분을 어디에 쓸까요?', '지금 "통과" 라고 적힌 세 문제는 정말로 통과한 것인가요?', NULL, NULL, '[]', 'choice', '["4번을 되는 데까지 써서 반쯤 된 코드를 낸다", "낸 세 문제에 빈 입력과 같은 값을 넣어 본다", "세 문제의 변수 이름과 주석을 알아보기 좋게 고친다", "더 할 것이 없으니 일찍 마치고 화면을 닫는다"]', 1, '예시만 통과한 코드는 **아직 맞은 것이 아닙니다.** 끝나지 않을 4번보다, 가장자리에서 틀렸을지 모를 세 문제를 지키는 편이 점수가 큽니다. 부분 점수가 있는 시험이라면 4번의 느린 답이라도 내는 것이 나을 수 있습니다. 시작하기 전에 **채점 방식**부터 읽어 두세요.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1837 AND order_index = 8);
